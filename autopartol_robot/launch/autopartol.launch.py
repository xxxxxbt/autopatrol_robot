import launch
import launch_ros
import os
from ament_index_python.packages import get_package_share_directory #找目录

def generate_launch_description():
    #获取默认的yaml路径
    package_path=get_package_share_directory('autopartol_robot')
    target_path=os.path.join(package_path,'config','partol_config.yaml')

    action_partol_node=launch_ros.actions.Node(
        package='autopartol_robot',
        executable='partol_node',
        output='screen',
        parameters=[target_path], #parameters是等于传参数，要记得有s
    )

    action_speaker_node=launch_ros.actions.Node(
        package='autopartol_robot',
        executable='speaker',
        output='screen',
    )

    return launch.LaunchDescription([
        action_speaker_node,
        action_partol_node,
        
    ])

# 之后要在setup.py里头操作一下，先导入from glob import glob，然后在data_files里头导入
# ('share/' + package_name+'/launch',glob('launch/*.launch.py')),同理只要是在功能包里面创建了新的文件夹，
# 文件夹里的文件要编译过去都是这样,形如：('share/' + package_name+'/config', ['config/partol_config.yaml']),