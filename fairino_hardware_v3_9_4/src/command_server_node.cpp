#include "fairino_hardware/command_server.hpp"
#include "rclcpp/rclcpp.hpp"
#include "fairino_hardware/CNDE_thread.hpp"
#include <cstdlib>
#include <memory>
#include <string>

int main(int argc, char *argv[]){
    //该main函数用于创建简化指令客户端的app
    rclcpp::init(argc,argv);
    rclcpp::executors::MultiThreadedExecutor mulexecutor;

    //创建用户指令节点
    auto command_server_node = std::make_shared<robot_command_thread>("fr_command_server");
    mulexecutor.add_node(command_server_node);
    //创建非实时状态反馈获取节点
    auto robot_state_node = std::make_shared<robot_recv_thread>("fr_state_brodcast");
    mulexecutor.add_node(robot_state_node);//状态反馈节点加入执行器
    // CNDE (UDP 20006 stream into shared memory) is off by default: nothing in this package
    // reads the shared memory, and the Python SDK, which runs reliably on the real controller,
    // does not use it. FAIRINO_CNDE=1 enables it.
    std::shared_ptr<CNDE_recv_thread> CNDE_node;
    const char* cnde = std::getenv("FAIRINO_CNDE");
    if(cnde != nullptr && std::string(cnde) == "1"){
        CNDE_node = std::make_shared<CNDE_recv_thread>("CNDE_thread");
        mulexecutor.add_node(CNDE_node);//状态反馈节点加入执行器
    }

    mulexecutor.spin();
    rclcpp::shutdown();

    return 0;
}
