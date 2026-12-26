#include <algorithm>
#include <cstdlib>
#include "fairino_hardware/fairino_hardware_interface.hpp"

namespace fairino_hardware{

hardware_interface::CallbackReturn FairinoHardwareInterface::on_init(const hardware_interface::HardwareInfo& sysinfo){
    if (hardware_interface::SystemInterface::on_init(sysinfo) != hardware_interface::CallbackReturn::SUCCESS) {
        return hardware_interface::CallbackReturn::ERROR;
    }
    info_ = sysinfo;//info_是父类中定义的变量

    // Controller IP: <param name="controller_ip"> in the URDF, else $FAIRINO_ROBOT_IP, else the default
    if (const char* env = std::getenv("FAIRINO_ROBOT_IP"); env && *env) {
        _controller_ip = env;
    }
    auto ip_param = info_.hardware_parameters.find("controller_ip");
    if (ip_param != info_.hardware_parameters.end() && !ip_param->second.empty()) {
        _controller_ip = ip_param->second;
    }
    RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "Controller IP: %s", _controller_ip.c_str());

    // Robot model this session is for: activation fails on any other robot.
    if (auto it = info_.hardware_parameters.find("expected_robot"); it != info_.hardware_parameters.end()) {
        _expected_robot = it->second;
    }
    if (auto it = info_.hardware_parameters.find("feedback_timeout");
        it != info_.hardware_parameters.end() && !it->second.empty()) {
        _feedback_timeout = std::stod(it->second);
    }

    // ServoJ cmdT must match the period at which write() is called, otherwise the
    // controller interpolates each target over the wrong time (stop-and-go motion).
    // <param name="servoj_cmd_period"> (s) > 1/rw_rate > the period passed to write().
    auto cmdt_param = info_.hardware_parameters.find("servoj_cmd_period");
    if (cmdt_param != info_.hardware_parameters.end() && !cmdt_param->second.empty()) {
        _servoj_cmd_period = std::stod(cmdt_param->second);
    } else if (info_.rw_rate > 0) {
        _servoj_cmd_period = 1.0 / info_.rw_rate;
    }
    if (_servoj_cmd_period > 0.0) {
        RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "ServoJ cmdT: %.4f s", _servoj_cmd_period);
    } else {
        RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "ServoJ cmdT: follows the write() period");
    }
    
    for (const hardware_interface::ComponentInfo& joint : info_.joints) {

        //指令部分
        if (joint.command_interfaces.size() != 1) {//开放servoJ
            RCLCPP_FATAL(rclcpp::get_logger("FairinoHardwareInterface"),
                        "Joint '%s' has %zu command interfaces found. 1 expected.", joint.name.c_str(),
                        joint.command_interfaces.size());
            return hardware_interface::CallbackReturn::ERROR;
        }

        if (joint.command_interfaces[0].name != hardware_interface::HW_IF_POSITION) {
            RCLCPP_FATAL(rclcpp::get_logger("FairinoHardwareInterface"),
                   "Joint '%s' have %s command interfaces found as first command interface. '%s' expected.",
                   joint.name.c_str(), joint.command_interfaces[0].name.c_str(), hardware_interface::HW_IF_POSITION);
            return hardware_interface::CallbackReturn::ERROR;
        }

        // if (joint.command_interfaces[1].name != hardware_interface::HW_IF_EFFORT){//预留，用于关节扭矩直接控制
        //     RCLCPP_FATAL(rclcpp::get_logger("FairinoHardwareInterface"),
        //            "Joint '%s' have %s command interfaces found as first command interface. '%s' expected.",
        //            joint.name.c_str(), joint.command_interfaces[1].name.c_str(), hardware_interface::HW_IF_EFFORT);
        //     return hardware_interface::CallbackReturn::ERROR;
        // }

        //关节状态部分
        if (joint.state_interfaces.size() != 1) {
            RCLCPP_FATAL(rclcpp::get_logger("FairinoHardwareInterface"), "Joint '%s' has %zu state interface. 3 expected.",
                        joint.name.c_str(), joint.state_interfaces.size());
            return hardware_interface::CallbackReturn::ERROR;
        }

        if (joint.state_interfaces[0].name != hardware_interface::HW_IF_POSITION) {
            RCLCPP_FATAL(rclcpp::get_logger("FairinoHardwareInterface"),
                        "Joint '%s' have %s state interface as first state interface. '%s' expected.", joint.name.c_str(),
                        joint.state_interfaces[0].name.c_str(), hardware_interface::HW_IF_POSITION);
            return hardware_interface::CallbackReturn::ERROR;
        }

        // if (joint.state_interfaces[1].name != hardware_interface::HW_IF_VELOCITY) {
        //     RCLCPP_FATAL(rclcpp::get_logger("FairinoHardwareInterface"),
        //                 "Joint '%s' have %s state interface as second state interface. '%s' expected.", joint.name.c_str(),
        //                 joint.state_interfaces[1].name.c_str(), hardware_interface::HW_IF_VELOCITY);
        //     return hardware_interface::CallbackReturn::ERROR;
        // }

        // if (joint.state_interfaces[2].name != hardware_interface::HW_IF_EFFORT) {
        //     RCLCPP_FATAL(rclcpp::get_logger("FairinoHardwareInterface"),
        //                 "Joint '%s' have %s state interface as third state interface. '%s' expected.", joint.name.c_str(),
        //                 joint.state_interfaces[2].name.c_str(), hardware_interface::HW_IF_EFFORT);
        //     return hardware_interface::CallbackReturn::ERROR;
        // }

    }
    return hardware_interface::CallbackReturn::SUCCESS;
}//end on_init



std::vector<hardware_interface::StateInterface> FairinoHardwareInterface::export_state_interfaces()
{
  std::vector<hardware_interface::StateInterface> state_interfaces;

  //导出关节相关的状态接口(位置，速度，扭矩)
  for (size_t i = 0; i < info_.joints.size(); ++i){
    state_interfaces.emplace_back(hardware_interface::StateInterface(
        info_.joints[i].name, hardware_interface::HW_IF_POSITION, &_jnt_position_state[i]));

    // state_interfaces.emplace_back(hardware_interface::StateInterface(
    //     info_.joints[i].name, hardware_interface::HW_IF_VELOCITY, &_jnt_velocity_state.at(i)));

    // state_interfaces.emplace_back(hardware_interface::StateInterface(
    //     info_.joints[i].name, hardware_interface::HW_IF_EFFORT, &_jnt_torque_state.at(i)));
  }

  //导出
  return state_interfaces;
}

std::vector<hardware_interface::CommandInterface> FairinoHardwareInterface::export_command_interfaces()
{
  std::vector<hardware_interface::CommandInterface> command_interfaces;
  for (size_t i = 0; i < info_.joints.size(); ++i) {
    command_interfaces.emplace_back(hardware_interface::CommandInterface(
        info_.joints[i].name, hardware_interface::HW_IF_POSITION, &_jnt_position_command[i]));

//     command_interfaces.emplace_back(hardware_interface::CommandInterface(//预留的扭矩控制接口
//         info_.joints[i].name, hardware_interface::HW_IF_EFFORT, &_jnt_torque_command.at(i)));
  }

  return command_interfaces;
}



hardware_interface::CallbackReturn FairinoHardwareInterface::on_activate(const rclcpp_lifecycle::State& previous_state)
{
    using namespace std::chrono_literals;
    RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "Starting ...please wait...");
    //做变量的初始化工作
    _ptr_robot = std::make_unique<FRRobot>();//创建机器人实例
    for(int i=0;i<6;i++){//初始化变量
        _jnt_position_command[i] = 0;
        _jnt_velocity_command[i] = 0;
        _jnt_torque_command[i] = 0;
        _jnt_position_state[i] = 0;
        _jnt_velocity_state[i] = 0;
        _jnt_torque_state[i] = 0;
    }
    _control_mode = 0;//默认是位置控制,0-位置控制，1-扭矩控制 2-速度控制
    try{
        return _activate();
    }catch(...){
        RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "SDK exception during activation");
        _shutdown_robot();
        return hardware_interface::CallbackReturn::ERROR;
    }
}

hardware_interface::CallbackReturn FairinoHardwareInterface::_activate()
{
    using namespace std::chrono_literals;
    errno_t returncode = _ptr_robot->RPC(_controller_ip.c_str());//建立xmlrpc连接
    rclcpp::sleep_for(200ms);//等待一段时间让控制器的rpc连接建立完毕
    if(returncode != 0){
        RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "机械臂SDK连接失败！请检查端口时候被占用");
        _shutdown_robot();
        return hardware_interface::CallbackReturn::ERROR;
    }else{
        RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "机械臂SDK连接成功！");
    }
    if(!_expected_robot.empty()){
        char model[64] = {0}, web[64] = {0}, controller[64] = {0};
        returncode = _ptr_robot->GetSoftwareVersion(model, web, controller);
        if(returncode != 0 || std::string(model).find(_expected_robot) == std::string::npos){
            RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"),
                         "Wrong robot: expected \"%s\", the controller reports \"%s\" (%s), code %d",
                         _expected_robot.c_str(), model, web, returncode);
            _shutdown_robot();
            return hardware_interface::CallbackReturn::ERROR;
        }
        RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "Robot: %s, software %s", model, web);
    }
    //做第一步的工作，读取当前状态数据
    JointPos jntpos;
    returncode = _ptr_robot->GetActualJointPosDegree(0,&jntpos);
    /*
    获取反馈位置后同步到指令位置以维持当前状态，如果发现读取失败，那么就无法激活插件，
    因为错误的反馈位置会导致初始指令位置下发出现严重偏差导致事故
    */
    if(returncode == 0){
        for(int j=0;j<6;j++){
            _jnt_position_command[j] = jntpos.jPos[j]/180.0*M_PI;
            _jnt_position_state[j] = _jnt_position_command[j];  // no zero state before the first read()
        }
        // Enter servo mode once for the whole session (without it each ServoJ stream
        // starts with a long delay on the controller); ended in on_deactivate.
        returncode = _ptr_robot->ServoMoveStart();
        if(returncode != 0){
            RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "ServoMoveStart failed: %d", returncode);
            _shutdown_robot();
            return hardware_interface::CallbackReturn::ERROR;
        }
        _servo_started = true;
        _last_frame = -1;
        _last_frame_time = std::chrono::steady_clock::now();
        RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"),"初始指令位置: %f,%f,%f,%f,%f,%f",_jnt_position_command[0],\
        _jnt_position_command[1],_jnt_position_command[2],_jnt_position_command[3],_jnt_position_command[4],_jnt_position_command[5]);    
        RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "机械臂硬件启动成功!");
        return hardware_interface::CallbackReturn::SUCCESS;
    }else{
        RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "读取初始关节角度错误，硬件无法启动！请检查通讯内容");
        _shutdown_robot();
        return hardware_interface::CallbackReturn::ERROR;
    }
}



hardware_interface::CallbackReturn FairinoHardwareInterface::on_deactivate(const rclcpp_lifecycle::State& previous_state)
{
    RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "Stopping ...please wait...");
    _shutdown_robot();
    RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "System successfully stopped!");
    return hardware_interface::CallbackReturn::SUCCESS;
}

FairinoHardwareInterface::~FairinoHardwareInterface()
{
    // Also reached when ros2_control_node exits while the hardware is still active
    _shutdown_robot();
}

void FairinoHardwareInterface::_shutdown_robot()
{
    if(!_ptr_robot){
        return;
    }
    try{
        if(_servo_started){
            _ptr_robot->ServoMoveEnd();
            _servo_started = false;
        }
        _ptr_robot->StopMotion();//停止机器人
    }catch(...){
        RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "SDK exception while stopping");
    }
    // CloseRPC() stops the SDK threads; ~FRRobot() before that frees the state buffer the
    // 20004 receive thread is still writing to. reset() (not release()) frees the object.
    _ptr_robot->CloseRPC();
    _ptr_robot.reset();
}



void FairinoHardwareInterface::_stop_after_fault()
{
    // Same connection on purpose: the controller accepts one client and reconnecting is not recovery.
    try{
        if(_servo_started){
            _ptr_robot->ServoMoveEnd();
            _servo_started = false;
        }
        int code = _ptr_robot->StopMotion();
        RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "StopMotion after fault returned %d", code);
    }catch(...){
        RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "SDK exception while stopping after a fault");
    }
}

hardware_interface::return_type FairinoHardwareInterface::read(const rclcpp::Time& time,const rclcpp::Duration& period)
{//从RTDE反馈数据中获取所需的位置，速度和扭矩信息
    // One packet gives the joints, the controller's faults and the packet counter. The
    // counter is the only proof of new measurements: the SDK keeps returning the last
    // packet when the controller has stopped sending.
    ROBOT_STATE_PKG pkg;
    error_t returncode;
    try{
        returncode = _ptr_robot->GetRobotRealTimeState(&pkg);
    }catch(...){
        RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "SDK exception in read()");
        _stop_after_fault();
        return hardware_interface::return_type::ERROR;
    }
    if(returncode != 0){
        RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "GetRobotRealTimeState failed: %d", returncode);
        _stop_after_fault();
        return hardware_interface::return_type::ERROR;
    }
    const auto now = std::chrono::steady_clock::now();
    if(pkg.frame_cnt != _last_frame){
        _last_frame = pkg.frame_cnt;
        _last_frame_time = now;
    }else if(std::chrono::duration<double>(now - _last_frame_time).count() > _feedback_timeout){
        RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "No new robot state for %.3f s: stopping", _feedback_timeout);
        _stop_after_fault();
        return hardware_interface::return_type::ERROR;
    }
    if(pkg.main_code != 0 || pkg.EmergencyStop != 0){
        RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "Controller fault %d/%d, emergency stop %d: stopping",
                     pkg.main_code, pkg.sub_code, pkg.EmergencyStop);
        _stop_after_fault();
        return hardware_interface::return_type::ERROR;
    }
    for(int i=0;i<6;i++){
        _jnt_position_state[i] = pkg.jt_cur_pos[i]/180.0*M_PI;//注意单位转换，moveit统一用弧度
    }
    //RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "System successfully read: %f,%f,%f,%f,%f,%f",_jnt_position_state[0],\
    _jnt_position_state[1],_jnt_position_state[2],_jnt_position_state[3],_jnt_position_state[4],_jnt_position_state[5]);

  return hardware_interface::return_type::OK;

}

hardware_interface::return_type FairinoHardwareInterface::write(const rclcpp::Time& time,const rclcpp::Duration& period)
{
    if(_control_mode == 0){//位置控制模式
        // end pointer is one past the last joint (it was &cmd[5], which skipped joint 6)
        if (std::any_of(&_jnt_position_command[0], &_jnt_position_command[6],\
            [](double c) { return not std::isfinite(c); })) {
            return hardware_interface::return_type::ERROR;
        }
        JointPos cmd;
        ExaxisPos extcmd{0,0,0,0};
        for(auto j=0;j<6;j++){
            cmd.jPos[j] = _jnt_position_command[j]/M_PI*180; //注意单位转换
        }
        //RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "ServoJ下发位置:%f,%f,%f,%f,%f,%f",\
            cmd.jPos[0],cmd.jPos[1],cmd.jPos[2],cmd.jPos[3],cmd.jPos[4],cmd.jPos[5]);
        double cmdT = _servoj_cmd_period > 0.0 ? _servoj_cmd_period
                                               : std::clamp(period.seconds(), 0.001, 0.016);
        int returncode;
        try{
            returncode = _ptr_robot->ServoJ(&cmd,&extcmd,0,0,static_cast<float>(cmdT),0,0);
        }catch(...){
            RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "SDK exception in ServoJ");
            _stop_after_fault();
            return hardware_interface::return_type::ERROR;
        }
        if(returncode != 0){
            // One rejected setpoint faults the hardware: no retry and no silent success.
            // controller_manager then deactivates the controllers; stop the arm here because
            // returning ERROR does not by itself stop it.
            RCLCPP_ERROR(rclcpp::get_logger("FairinoHardwareInterface"), "ServoJ rejected, error code %d: stopping", returncode);
            _stop_after_fault();
            return hardware_interface::return_type::ERROR;
        }
    }else if(_control_mode == 1){//扭矩控制模式
        if (std::any_of(&_jnt_torque_command[0], &_jnt_torque_command[6],\
            [](double c) { return not std::isfinite(c); })) {
            return hardware_interface::return_type::ERROR;
        }
        //_ptr_robot->write(_jnt_torque_command);//注意单位转换
    }else{
        RCLCPP_INFO(rclcpp::get_logger("FairinoHardwareInterface"), "指令发送错误:未识别当前所处控制模式");
        return hardware_interface::return_type::ERROR;
    }
 
    return hardware_interface::return_type::OK;
}


}//end namesapce

#include "pluginlib/class_list_macros.hpp"
PLUGINLIB_EXPORT_CLASS(fairino_hardware::FairinoHardwareInterface, hardware_interface::SystemInterface)
