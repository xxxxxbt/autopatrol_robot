import rclpy
from geometry_msgs.msg import PoseStamped,Pose
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.node import Node
from tf2_ros import TransformListener, Buffer
from tf_transformations import euler_from_quaternion,quaternion_from_euler
import rclpy.time
import math
from autopartol_interfaces.srv import SpeechText
from sensor_msgs.msg import Image #消息接口
from cv_bridge import CvBridge #图像格式转换
import cv2 #保存图像

# 编写巡检控制节点，导航点配置文件用param，相机节点、导航系统用Topic，导航播报用Service
class PartolNode(BasicNavigator):
    def __init__(self, node_name='partol_node'):
        super().__init__(node_name)
        # 声明相关参数
        self.declare_parameter('initial_point',[0.0,0.0,0.0])
        self.declare_parameter('target_points',[0.0,0.0,0.0,1.0,1.0,1.57])
        self.initial_point=self.get_parameter('initial_point').value
        self.target_points=self.get_parameter('target_points').value
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)
        self.speech_client=self.create_client(SpeechText,'speech_text')
        # 订阅与保存图像相关定义
        self.declare_parameter('image_save_path', '')
        self.image_save_path = self.get_parameter('image_save_path').value
        self.bridge = CvBridge()
        self.latest_image = None
        self.subscription_image = self.create_subscription(
            Image, '/camera_sensor/image_raw', self.image_callback, 10)
        
    def image_callback(self, msg):
        """
        将最新的消息放到 latest_image 中
        """
        self.latest_image = msg

    def record_image(self):
        """
        记录图像
        """
        if self.latest_image is not None:
          pose = self.get_current_pose()
          cv_image = self.bridge.imgmsg_to_cv2(self.latest_image)
          cv2.imwrite(f'{self.image_save_path}image_{pose.translation.x:3.2f}_{pose.translation.y:3.2f}.png', cv_image)


    def get_pose_by_xyyaw(self,x,y,yaw):
        # 返回PoseStamped对象,意思是把目标点转成真的可以去的点位
        pose=PoseStamped()
        pose.header.frame_id = 'map'
        # 坐标
        pose.pose.position.x=x
        pose.pose.position.y=y
        # 角度，顺序是xyzw
        qua=quaternion_from_euler(0,0,yaw)
        pose.pose.orientation.x=qua[0]
        pose.pose.orientation.y=qua[1]
        pose.pose.orientation.z=qua[2]
        pose.pose.orientation.w=qua[3]
        return pose


    def init_robot_pose(self):
        # 初始化机器人的位姿
        # 获取位姿
        self.initial_point_=self.get_parameter('initial_point').value
        init_point=self.get_pose_by_xyyaw(self.initial_point_[0],self.initial_point_[1],self.initial_point_[2])

        self.setInitialPose(init_point)
        self.waitUntilNav2Active() #等待导航可用


    def get_target_points(self):
        # 获得目标点的集合,把参数的一维数组搞成二维
        points=[]
        target_points_=self.get_parameter('target_points').value
        if len(target_points_)%3!=0:
            self.get_logger().info('error!!')
            return []
        for index in range(0,len(target_points_),3):
            x=target_points_[index]
            y=target_points_[index+1]
            yaw=target_points_[index+2]
            points.append([x,y,yaw])
            self.get_logger().info(f"{index}->{x},{y},{yaw}")
        return points


    def get_current_pose(self):
        # 获得现在的位置
        try:
            tf = self.buffer.lookup_transform(
                'map', 'base_footprint', rclpy.time.Time(seconds=0), rclpy.time.Duration(seconds=1))
            transform = tf.transform
            rotation_euler = euler_from_quaternion([
                transform.rotation.x,
                transform.rotation.y,
                transform.rotation.z,
                transform.rotation.w
            ])
            self.get_logger().info(f'平移:{transform.translation},旋转四元数:{transform.rotation}:旋转欧拉角:{rotation_euler}')
            return transform
        except Exception as e:
            self.get_logger().warn(f'不能够获取坐标变换，原因: {str(e)}')


    def nav_to_pose(self,target_pose):
        # 导航去目标点
        self.waitUntilNav2Active()
        result = self.goToPose(target_pose)
        while not self.isTaskComplete():
            feedback=self.getFeedback()
            self.get_logger().info(f'剩余距离：{feedback.distance_remaining}')

        result = self.getResult()
        if result == TaskResult.SUCCEEDED:
            self.get_logger().info('导航结果：成功')
        elif result == TaskResult.CANCELED:
            self.get_logger().warn('导航结果：被取消')
        elif result == TaskResult.FAILED:
            self.get_logger().error('导航结果：失败')
        else:
            self.get_logger().error('导航结果：返回状态无效')

    def speech_service(self,text):
        #调用服务合成语音
        while not self.speech_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('语音服务未上线，等待中...')
        request=SpeechText.Request()
        request.text=text
        future=self.speech_client.call_async(request)
        rclpy.spin_until_future_complete(self,future)
        if future.result() is not None:
            response=future.result()
            if response.result == True:
                self.get_logger().info(f'语音播报成功：{text}')
            else:
                self.get_logger().warn(f'语音播报失败：{text}')
        else:
            self.get_logger().warn('语音服务响应失败')




def main():
    rclpy.init()
    patrol = PartolNode() #节点
    patrol.speech_service('正在准备初始化位置')
    # rclpy.spin(partrol)
    patrol.init_robot_pose()
    patrol.speech_service('初始化完成')
    while rclpy.ok():
        points=patrol.get_target_points()
        for point in points:
            x,y,yaw=point[0],point[1],point[2]
            target_pose=patrol.get_pose_by_xyyaw(x,y,yaw)
            patrol.speech_service(f'正在准备前往{x},{y}目标点')
            patrol.nav_to_pose(target_pose)
            patrol.speech_service(text=f"已到达目标点{x},{y},准备记录图像")
            patrol.record_image()
            patrol.speech_service(text=f"图像记录完成")
    rclpy.shutdown()

if __name__ == '__main__':
    main()
