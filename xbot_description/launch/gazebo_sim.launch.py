import launch
import launch_ros
import os
from ament_index_python.packages import get_package_share_directory #找目录

def generate_launch_description():
    #获取默认的功能包路径
    urdf_package_path=get_package_share_directory('xbot_description')
    xacro_path=os.path.join(urdf_package_path,'urdf','xbot/xbot.urdf.xacro')

    #获取默认的rviz路径
    #default_rviz_path=os.path.join(urdf_package_path,'config','display_robot_model1.rviz')

    #获取默认的gazebo路径
    default_gazebo_path=os.path.join(urdf_package_path,'world','new_one.world')

    #声明一个urdf目录的参数，方便修改
    action_declare_mode_path=launch.actions.DeclareLaunchArgument(
        name='model',
        default_value=str(xacro_path),
        description='加载的文件模型路径'
    )

    #通过路径获取内容，以便作为参数传入robot_state_publisher
    #不可以直接用action_declare_mode_path，因为这样更改后参数值没更新,所以这里用两次替换来读取内容
    substitutions_command_result=launch.substitutions.Command(['xacro ',launch.substitutions.LaunchConfiguration('model')])
    robot_description_value=launch_ros.parameter_descriptions.ParameterValue(substitutions_command_result,value_type=str)

    action_robot_state_publisher=launch_ros.actions.Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description':robot_description_value}] #parameters是等于传参数，要记得有s
        #env = {'LANG':'en_US.UTF-8'} 用来设置环境变量的，不过设置了跑不了
    )

    #gazebo相当于仿真，自会知道角度，所以不用这个了，用一个自带的launch
    #action_joint_state_publisher=launch_ros.actions.Node(
        #package='joint_state_publisher',
        #executable='joint_state_publisher'
    #)

    #调用launch启动房子模型
    action_launch_gazebo=launch.actions.IncludeLaunchDescription(
        launch.launch_description_sources.PythonLaunchDescriptionSource(
            [get_package_share_directory('gazebo_ros'),'/launch','/gazebo.launch.py']
        ),
        launch_arguments=[('world',default_gazebo_path),('verbose','true')]
    )
    #调用node把xacro转换成sdf,通过读取 读取xacro的话题
    action_spawn_entity=launch_ros.actions.Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic','/robot_description','-entity','xbot']
    )

    #action_rviz_node=launch_ros.actions.Node(
        #package='rviz2',
        #executable='rviz2',
        #arguments=['-d',default_rviz_path] #atguments是在命令行后加东西，要记得有s
    #)

    #运行ros2_control关节状态发布控制器
    action_load_joint_state_controller=launch.actions.ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active','xbot_joint_state_broadcaster'],
        output='screen'
    )
    # 运行ros2_control力控制器
    # action_load_effort_controller=launch.actions.ExecuteProcess(
    #     cmd=['ros2', 'control', 'load_controller', '--set-state', 'active','xbot_effort_controller'],
    #     output='screen'
    # )
    # 两轮差速控制器，和上面的力控二选一免得打架了
    action_load_diff_driver_controller=launch.actions.ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active','xbot_diff_drive_controller'],
        output='screen'
    )



    return launch.LaunchDescription([
        action_declare_mode_path,
        action_robot_state_publisher,
        action_launch_gazebo,
        action_spawn_entity,
        #用事件确保让ros2_control关节状态发布控制器先启动再运行
        launch.actions.RegisterEventHandler(
            event_handler=launch.event_handlers.OnProcessExit(
                target_action=action_spawn_entity,
                on_exit=[action_load_joint_state_controller],
            )
        ),
        launch.actions.RegisterEventHandler(
            event_handler=launch.event_handlers.OnProcessExit(
                target_action=action_load_joint_state_controller,
                on_exit=[action_load_diff_driver_controller],
            )
        ),
        #action_joint_state_publisher,
        #action_rviz_node,
    ])