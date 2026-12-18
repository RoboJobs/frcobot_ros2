| ROS command | cat | reply | server | XML-RPC method (sent) | 192.168.50.2 |
|---|---|---|---|---|---|
| `GetVersion()` | local | `0,fairino_hardware:V3.0.0` | alive | — () |  |
| `GetMsgVersion()` | local | `0,fairino_msgs:V3.0.4` | alive | — () |  |
| `JNTPoint(1,0,-90,90,-90,-90,0)` | local | `0` | alive | — () |  |
| `CARTPoint(1,-100,-300,300,180,0,0)` | local | `0` | alive | — () |  |
| `GET(JNT,1)` | local | `0.000000,-90.000000,90.000000,` | alive | — () |  |
| `GET(CART,1)` | local | `-100.000000,-300.000000,300.00` | alive | — () |  |
| `GetRobotVersion()` | read | `0,robot:` | alive | GetSoftwareVersion () | unprobed |
| `GetControllerVersion()` | read | `0,robot_controller:` | alive | GetSoftwareVersion () | unprobed |
| `GetErrorCode()` | read | `0,0` | alive | — () |  |
| `GetWeldingBreakOffState()` | read | `0,0,0` | alive | — () |  |
| `GetTCPOffset(0)` | read | `0,0.000000,0.000000,0.000000,0` | alive | GetTCPOffset (i) | unprobed |
| `GetDHCompensation()` | read | `0,0.000000,0.000000,0.000000,0` | alive | GetDHCompensation () | n/a |
| `GetLuaList()` | read | `` | alive | GetLuaList () | unprobed |
| `GetDIConfig()` | read | `0,0,0,0,0,0,0,0,0` | alive | GetDIConfig () | NOT-ON-CONTROLLER |
| `GetDOConfig()` | read | `0,0,0,0,0,0,0,0,0` | alive | GetDOConfig () | NOT-ON-CONTROLLER |
| `GetToolDIConfig()` | read | `0,0,0` | alive | GetToolDIConfig () | NOT-ON-CONTROLLER |
| `GetDIConfigLevel()` | read | `0,0,0,0,0,0,0,0,0` | alive | GetDIConfigLevel () | NOT-ON-CONTROLLER |
| `GetDOConfigLevel()` | read | `0,0,0,0,0,0,0,0,0` | alive | GetDOConfigLevel () | NOT-ON-CONTROLLER |
| `GetToolDIConfigLevel()` | read | `0,0,0` | alive | GetToolDIConfigLevel () | NOT-ON-CONTROLLER |
| `GetStandardDILevel()` | read | `0,0,0,0,0,0,0,0,0` | alive | GetStandardDILevel () | NOT-ON-CONTROLLER |
| `GetStandardDOLevel()` | read | `0,0,0,0,0,0,0,0,0` | alive | GetStandardDOLevel () | NOT-ON-CONTROLLER |
| `WeldingGetCheckArcInterruptionParam()` | read | `0,0,0` | alive | WeldingGetCheckArcInterruptionParam () | unprobed |
| `WeldingGetReWeldAfterBreakOffParam()` | read | `0,0,0.000000,0.000000,0` | alive | WeldingGetReWeldAfterBreakOffParam () | unprobed |
| `WeldingGetCurrentRelation()` | read | `0,0.000000,0.000000,0.000000,0` | alive | WeldingGetCurrentRelation () | unprobed |
| `WeldingGetVoltageRelation()` | read | `0,0.000000,0.000000,0.000000,0` | alive | WeldingGetVoltageRelation () | unprobed |
| `GetExDevProtocol()` | read | `0,29122` | alive | GetExDevProtocol () | n/a |
| `AuxServoGetParam(1)` | read | `0,0,0,0,0,0.000000` | alive | AuxServoGetParam (i) | ok |
| `AuxServoGetAcc()` | read | `0,0.000000,0.000000` | alive | AuxServoGetAcc () | n/a |
| `AuxServoGetEmergencyStopAcc()` | read | `0,0.000000,0.000000` | alive | AuxServoGetEmergencyStopAcc () | n/a |
| `ExtDevGetUDPComParam()` | read | `0,,0,0,0,0,0,0,0,0,0` | alive | ExtDevGetUDPComParam () | n/a |
| `GetCtrlOpenLUAName()` | read | `0,,,,` | alive | GetCtrlOpenLUAName () | n/a |
| `ExtAxisGetCoord()` | read | `0,0.000000,0.000000,0.000000,0` | alive | ExtAxisGetCoord () | n/a |
| `GetTrajectoryPointNum()` | read | `0` | alive | — () |  |
| `GetInverseKin(0,-100,-300,300,180,0,0,)` | read | `0,0.000000,0.000000,0.000000,0` | alive | GetInverseKin (iAi) | unprobed |
| `SetSpeed(20)` | config | `0` | alive | SetSpeed (i) | unprobed |
| `Mode(0)` | config | `0` | alive | Mode (i) | unprobed |
| `DragTeachSwitch(0)` | config | `0` | alive | DragTeachSwitch (i) | ok |
| `RobotEnable(1)` | config | `0` | alive | RobotEnable (i) | unprobed |
| `SetToolCoord(1,0,0,10,0,0,0)` | config | `0` | alive | SetToolCoord (iAiiii) | unprobed |
| `SetToolList(1,0,0,10,0,0,0)` | config | `0` | alive | SetToolList (iAiii) | unprobed |
| `SetExToolCoord(1,0,0,0,0,0,0,0,0,0,0,0,)` | config | `0` | alive | SetExToolCoord (iAA) | unprobed |
| `SetExToolList(1,0,0,0,0,0,0,0,0,0,0,0,)` | config | `0` | alive | SetExToolList (iAA) | unprobed |
| `SetWObjCoord(1,0,0,0,0,0,0)` | config | `0` | alive | SetWObjCoord (iAi) | unprobed |
| `SetWObjList(1,0,0,0,0,0,0)` | config | `0` | alive | SetWObjList (iAi) | unprobed |
| `SetLoadWeight(0,0)` | config | `0` | alive | SetLoadWeight (id) | unprobed |
| `SetLoadCoord(0,0,0)` | config | `0` | alive | SetLoadCoord (dddi) | unprobed |
| `SetRobotInstallPos(0)` | config | `0` | alive | SetRobotInstallPos (i) | unprobed |
| `SetRobotInstallAngle(0,0)` | config | `0` | alive | SetRobotInstallAngle (dd) | unprobed |
| `SetAnticollision(0,100,100,100,100,100,10)` | config | `0` | alive | SetAnticollision (iAi) | unprobed |
| `SetCollisionStrategy(0,1000,250,250)` | config | `0` | alive | SetCollisionStrategy (iiiiA) | unprobed |
| `SetFrictionValue_level(0.5,0.5,0.5,0.5,0.5,0.5)` | config | `0` | alive | SetFrictionValue_level (A) | unprobed |
| `SetFrictionValue_wall(0.5,0.5,0.5,0.5,0.5,0.5)` | config | `0` | alive | SetFrictionValue_wall (A) | unprobed |
| `SetFrictionValue_ceiling(0.5,0.5,0.5,0.5,0.5,0.5)` | config | `0` | alive | SetFrictionValue_ceiling (A) | unprobed |
| `SetFrictionValue_freedom(0.5,0.5,0.5,0.5,0.5,0.5)` | config | `0` | alive | SetFrictionValue_freedom (A) | unprobed |
| `FrictionCompensationOnOff(0)` | config | `0` | alive | FrictionCompensationOnOff (i) | ok |
| `SetTcp4RefPoint(1)` | config | `0` | alive | SetTcp4RefPoint (i) | unprobed |
| `ComputeTcp4()` | config | `0,0.000000,0.000000,0.000000,0` | alive | ComputeTcp4 () | n/a |
| `SetToolPoint(1)` | config | `0` | alive | SetToolPoint (i) | unprobed |
| `ComputeTool()` | config | `0,0.000000,0.000000,0.000000,0` | alive | ComputeTool () | n/a |
| `ComputeToolCoordWithPoints(0,0,-90,90,-90,-90,0,10,)` | config | `0,0.000000,0.000000,0.000000,0` | alive | ComputeToolCoordWithPoints (iAAAAAA) | ok |
| `ComputeWObjCoordWithPoints(0,-100,-300,300,180,0,0,)` | config | `0,0.000000,0.000000,0.000000,0` | alive | ComputeWObjCoordWithPoints (iAAAi) | ok |
| `SetDIConfig(0,0,0,0,0,0,0,0)` | config | `0` | alive | SetDIConfig (A) | NOT-ON-CONTROLLER |
| `SetDOConfig(0,0,0,0,0,0,0,0)` | config | `0` | alive | SetDOConfig (A) | NOT-ON-CONTROLLER |
| `SetToolDIConfig(0,0)` | config | `0` | alive | SetToolDIConfig (A) | NOT-ON-CONTROLLER |
| `SetDIConfigLevel(0,0,0,0,0,0,0,0)` | config | `0` | alive | SetDIConfigLevel (A) | NOT-ON-CONTROLLER |
| `SetDOConfigLevel(0,0,0,0,0,0,0,0)` | config | `0` | alive | SetDOConfigLevel (A) | NOT-ON-CONTROLLER |
| `SetToolDIConfigLevel(0,0)` | config | `0` | alive | SetToolDIConfigLevel (A) | NOT-ON-CONTROLLER |
| `SetStandardDILevel(0,0,0,0,0,0,0,0)` | config | `0` | alive | SetStandardDILevel (A) | NOT-ON-CONTROLLER |
| `SetStandardDOLevel(0,0,0,0,0,0,0,0)` | config | `0` | alive | SetStandardDOLevel (A) | NOT-ON-CONTROLLER |
| `PointsOffsetEnable(0,0,0,0,0,0,0)` | config | `0` | alive | PointsOffsetEnable (iA) | unprobed |
| `PointsOffsetDisable()` | config | `0` | alive | PointsOffsetDisable () | unprobed |
| `ResetAllError()` | config | `0` | alive | ResetAllError () | unprobed |
| `SetDO(0,0)` | io | `0` | alive | SetDO (iiii) | unprobed |
| `SetToolDO(0,0)` | io | `0` | alive | SetToolDO (iiii) | unprobed |
| `SetAO(0,0)` | io | `0` | alive | SetAO (idi) | unprobed |
| `SetToolAO(0,0)` | io | `0` | alive | SetToolAO (idi) | unprobed |
| `SetAuxDO(0,0)` | io | `0` | alive | SetAuxDO (iiii) | unprobed |
| `SetAuxAO(0,0)` | io | `0` | alive | SetAuxAO (idi) | unprobed |
| `ScriptLoad(/fruser/test.lua)` | program | `0` | alive | ProgramLoad (s) | unprobed |
| `ScriptStop()` | program | `0` | alive | ProgramStop () | unprobed |
| `ScriptPause()` | program | `0` | alive | ProgramPause () | unprobed |
| `ScriptResume()` | program | `0` | alive | ProgramResume () | unprobed |
| `LuaDelete(nonexistent_compat_test.)` | program | `0` | alive | FileDelete (is) | skipped |
| `TrajectoryJDelete(nonexistent_compat_test.)` | program | `0` | alive | FileDelete (is) | skipped |
| `LoadTrajectoryJ(/fruser/traj/nonexistent)` | program | `0` | alive | <unparsed: not well-formed (invalid token): line 3, column 50> (parse-error:not well-formed (invalid token): line 3, column 50) | NOT-ON-CONTROLLER |
| `GetTrajectoryStartPose(/fruser/traj/nonexistent)` | program | `0.000000,0.000000,0.000000,0.0` | alive | GetTrajectoryStartPose (s) | unprobed |
| `SetTrajectoryJSpeed(50)` | program | `0` | alive | SetTrajectoryJSpeed (d) | unprobed |
| `ActGripper(1,0)` | peripheral | `0` | alive | ActGripper (ii) | ok |
| `MoveGripper(1,0)` | peripheral | `0` | alive | MoveGripper (iiiiiiidii) | unprobed |
| `ExtAxisServoOn(1,0)` | peripheral | `0` | alive | ExtAxisServoOn (ii) | ok |
| `ExtAxisSetHoming(1,0,10,1)` | peripheral | `0` | alive | ExtAxisSetHoming (iidd) | ok |
| `ExtAxisSetRefPoint(1)` | peripheral | `0` | alive | ExtAxisSetRefPoint (i) | ok |
| `ExtAxisComputeECoordSys()` | peripheral | `-1` | alive | ExtAxisComputeECoordSys () | n/a |
| `ExtAxisActiveECoordSys(1,1,0,0,0,0,0,0,0)` | peripheral | `0` | alive | ExtAxisActiveECoordSys (iiddddddi) | ok |
| `SetAxisDHParaConfig(1,0,0,0,0,0,0,0,0)` | peripheral | `0` | alive | SetAxisDHParaConfig (idddddddd) | unprobed |
| `ExtDevLoadUDPDriver()` | peripheral | `0` | alive | ExtDevLoadUDPDriver () | n/a |
| `StopExtAxisJog(1)` | peripheral | `0` | alive | — () |  |
| `SetExAxisCmdDoneTime(1000)` | peripheral | `0` | alive | SetExAxisCmdDoneTime (A) | NOT-ON-CONTROLLER |
| `SetRobotPosToAxis(1)` | peripheral | `0` | alive | SetRobotPosToAxis (i) | unprobed |
| `ExtDevSetUDPComParam(192.168.58.88,2021,2,50,)` | peripheral | `0` | alive | ExtDevSetUDPComParam (siiiiiiiii) | partial(10) |
| `ExtDevUDPClientComReset()` | peripheral | `0` | alive | ExtDevUDPClientComReset () | n/a |
| `ExtDevUDPClientComClose()` | peripheral | `0` | alive | ExtDevUDPClientComClose () | n/a |
| `AuxServoSetParam(1,1,1,1,131072,15.45)` | peripheral | `0` | alive | AuxServoSetParam (iiiiid) | ok |
| `AuxServoEnable(1,0)` | peripheral | `0` | alive | AuxServoEnable (ii) | ok |
| `AuxServoSetControlMode(1,0)` | peripheral | `0` | alive | AuxServoSetControlMode (ii) | ok |
| `AuxServoClearError(1)` | peripheral | `0` | alive | AuxServoClearError (i) | ok |
| `AuxServoSetStatusID(1)` | peripheral | `0` | alive | AuxServoSetStatusID (i) | ok |
| `AuxServoSetAcc(3000,3000)` | peripheral | `0` | alive | AuxServoSetAcc (dd) | ok |
| `AuxServoSetEmergencyStopAcc(5000,5000)` | peripheral | `0` | alive | AuxServoSetEmergencyStopAcc (dd) | ok |
| `TractorEnable(0)` | peripheral | `0` | alive | TractorEnable (i) | unprobed |
| `TractorStop()` | peripheral | `0` | alive | ProgramStop () | unprobed |
| `WeldingSetCurrent(0,0,0,0)` | peripheral | `0` | alive | WeldingSetCurrent (idii) | unprobed |
| `WeldingSetVoltage(0,0,0,0)` | peripheral | `0` | alive | WeldingSetVoltage (idii) | unprobed |
| `WeldingSetCheckArcInterruptionParam(0,200)` | peripheral | `0` | alive | WeldingSetCheckArcInterruptionParam (ii) | unprobed |
| `WeldingSetReWeldAfterBreakOffParam(0,5,50,0)` | peripheral | `0` | alive | WeldingSetReWeldAfterBreakOffParam (iddi) | unprobed |
| `WeldingSetCurrentRelation(0,400,0,10,0)` | peripheral | `0` | alive | WeldingSetCurrentRelation (ddddi) | unprobed |
| `WeldingSetVoltageRelation(0,40,0,10,1)` | peripheral | `0` | alive | WeldingSetVoltageRelation (ddddi) | unprobed |
| `SetArcDoneExtDiNum(0)` | peripheral | `0` | alive | SetArcDoneExtDiNum (i) | unprobed |
| `SetWeldReadyExtDiNum(0)` | peripheral | `0` | alive | SetWeldReadyExtDiNum (i) | unprobed |
| `SetExtDIWeldBreakOffRecover(0,1)` | peripheral | `0` | alive | SetExtDIWeldBreakOffRecover (ii) | unprobed |
| `SetWireReverseFeedExtDoNum(0)` | peripheral | `0` | alive | SetWireReverseFeedExtDoNum (i) | unprobed |
| `SetWireForwardFeedExtDoNum(0)` | peripheral | `0` | alive | SetWireForwardFeedExtDoNum (i) | unprobed |
| `SetAirControlExtDoNum(0)` | peripheral | `0` | alive | SetAirControlExtDoNum (i) | unprobed |
| `SetArcStartExtDoNum(0)` | peripheral | `0` | alive | SetArcStartExtDoNum (i) | unprobed |
| `SetWireSearchExtDIONum(0,0)` | peripheral | `0` | alive | SetWireSearchExtDIONum (ii) | unprobed |
| `SetWeldMachineCtrlMode(0,0)` | peripheral | `0` | alive | SetWeldMachineCtrlMode (ii) | unprobed |
| `SetForwardWireFeed(0,0)` | peripheral | `0` | alive | SetForwardWireFeed (ii) | unprobed |
| `SetReverseWireFeed(0,0)` | peripheral | `0` | alive | SetReverseWireFeed (ii) | unprobed |
| `SetAspirated(0,0)` | peripheral | `0` | alive | SetAspirated (ii) | unprobed |
| `ArcWeldTraceAIChannelCurrent(4)` | peripheral | `0` | alive | ArcWeldTraceAIChannelCurrent (i) | ok |
| `ArcWeldTraceAIChannelVoltage(5)` | peripheral | `0` | alive | ArcWeldTraceAIChannelVoltage (i) | ok |
| `ArcWeldTraceCurrentPara(0,10,0,100)` | peripheral | `0` | alive | ArcWeldTraceCurrentPara (dddd) | ok |
| `ArcWeldTraceVoltagePara(0,10,0,100)` | peripheral | `0` | alive | ArcWeldTraceVoltagePara (dddd) | ok |
| `SetCtrlOpenLUAName(0,CtrlDev_compat.lua)` | peripheral | `0` | alive | SetCtrlOpenLUAName (is) | unprobed |
| `UnloadCtrlOpenLUA(0)` | peripheral | `0` | alive | UnloadCtrlOpenLUA (i) | unprobed |
| `SetExDevProtocol(4096)` | peripheral | `0` | alive | SetExDevProtocol (i) | unprobed |
| `FT_InsertComp(0,3,10,1000,10,10)` | peripheral | `-1` | alive | — () |  |
| `ResetAllError()` | motion | `0` | alive | ResetAllError () | unprobed |
| `RobotEnable(1)` | motion | `0` | alive | RobotEnable (i) | unprobed |
| `Mode(0)` | motion | `0` | alive | Mode (i) | unprobed |
| `SetSpeed(10)` | motion | `0` | alive | SetSpeed (i) | unprobed |
| `JNTPoint(1,153.695,-55.862,-138.7)` | motion | `0` | alive | — () |  |
| `JNTPoint(2,154.695,-55.862,-138.7)` | motion | `0` | alive | — () |  |
| `JNTPoint(3,154.195,-55.362,-138.7)` | motion | `0` | alive | — () |  |
| `MoveJ(JNT2,10,0,0)` | motion | `0` | alive | GetForwardKin (A) | unprobed |
| | | | | MoveJ (AAiidddAdiA) | unprobed |
| `MoveJ(JNT1,10,0,0)` | motion | `0` | alive | GetForwardKin (A) | unprobed |
| | | | | MoveJ (AAiidddAdiA) | unprobed |
| `MoveL(JNT2,10,0,0)` | motion | `0` | alive | GetForwardKin (A) | unprobed |
| | | | | MoveL (A) | unprobed |
| `MoveL(JNT1,10,0,0)` | motion | `0` | alive | GetForwardKin (A) | unprobed |
| | | | | MoveL (A) | unprobed |
| `MoveC(JNT3,JNT2,10,0,0)` | motion | `0` | alive | GetForwardKin (A) | unprobed |
| | | | | GetForwardKin (A) | unprobed |
| | | | | MoveC (A) | unprobed |
| `MoveJ(JNT1,10,0,0)` | motion | `0` | alive | GetForwardKin (A) | unprobed |
| | | | | MoveJ (AAiidddAdiA) | unprobed |
| `SplineStart()` | motion | `0` | alive | SplineStart () | unprobed |
| `SplinePTP(JNT2,10,0,0)` | motion | `0` | alive | GetForwardKin (A) | unprobed |
| | | | | SplinePTP (AAiiddd) | unprobed |
| `SplinePTP(JNT1,10,0,0)` | motion | `0` | alive | GetForwardKin (A) | unprobed |
| | | | | SplinePTP (AAiiddd) | unprobed |
| `SplineEnd()` | motion | `0` | alive | SplineEnd () | unprobed |
| `StartJOG(0,1,1,5,10,1)` | motion | `0` | alive | StartJOG (iiiddd) | unprobed |
| `StopJOG(1)` | motion | `0` | alive | StopJOG (i) | unprobed |
| `ImmStopJOG()` | motion | `0` | alive | ImmStopJOG () | unprobed |
| `MoveJ(JNT1,10,0,0)` | motion | `0` | alive | GetForwardKin (A) | unprobed |
| | | | | MoveJ (AAiidddAdiA) | unprobed |
| `ServoJ(153.695,-55.862,-138.788)` | motion | `0` | alive | ServoJ (AAdddddi) | unprobed |
| `ServoJ(153.695,-55.862,-138.788)` | motion | `0` | alive | ServoJ (AAdddddi) | unprobed |
| `StopMotion()` | motion | `0` | alive | — () |  |
