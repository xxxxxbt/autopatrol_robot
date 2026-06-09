import rclpy
from rclpy.node import Node
from autopartol_interfaces.srv import SpeechText
import espeakng

class Speaker(Node):
    def __init__(self, node_name):
        super().__init__(node_name)
        self.speech_service=self.create_service(SpeechText,'speech_text',self.service_call_back)
        self.speaker_=espeakng.Speaker()
        self.speaker_.voice='zh'

    def service_call_back(self,request,response):
        self.get_logger().info(f'开始读：{request.text}')
        self.speaker_.say(request.text)
        self.speaker_.wait()
        response.result=True
        return response
    
def main():
    rclpy.init()
    node = Speaker('speaker') #节点
    rclpy.spin(node)
    rclpy.shutdown()
