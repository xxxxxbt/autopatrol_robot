import launch
import launch_ros
import os
from ament_index_python.packages import get_package_share_directory #找目录

def generate_launch_description():
    #获取默认的urdf路径
    urdf_package_path=get_package_share_directory('xbot_description')
    urdf_path=os.path.join(urdf_package_path,'urdf','first_bot.urdf')
    #获取默认的rviz路径
    default_rviz_path=os.path.join(urdf_package_path,'config','display_robot_model1.rviz')

    #声明一个urdf目录的参数，方便修改
    action_declare_mode_path=launch.actions.DeclareLaunchArgument(
        name='model',
        default_value=str(urdf_path),
        description='加载的文件模型路径'
    )

    #通过路径获取内容，以便作为参数传入robot_state_publisher
    #不可以直接用action_declare_mode_path，因为这样更改后参数值没更新,所以这里用两次替换来读取内容
    substitutions_command_result=launch.substitutions.Command(['xacro ',launch.substitutions.LaunchConfiguration('model')])
    robot_description_value=launch_ros.parameter_descriptions.ParameterValue(substitutions_command_result,value_type=str)

    #with open(urdf_path, 'r') as f:
        #robot_description_content = f.read()

    action_robot_state_publisher=launch_ros.actions.Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description':robot_description_value}], #parameters是等于传参数，要记得有s
        #env = {'LANG':'en_US.UTF-8'} 用来设置环境变量的，不过设置了跑不了
    )

    action_joint_state_publisher=launch_ros.actions.Node(
        package='joint_state_publisher',
        executable='joint_state_publisher'
    )

    action_rviz_node=launch_ros.actions.Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d',default_rviz_path] #atguments是在命令行后加东西，要记得有s
    )

    return launch.LaunchDescription([
        action_declare_mode_path,
        action_robot_state_publisher,
        action_joint_state_publisher,
        action_rviz_node,
    ])