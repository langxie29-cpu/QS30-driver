# RC008 T5 启动控制逻辑参考实现 (确定性, 可测试)
# 接口: 输入 v_line_ok, hv_ready, hv_bus_safe, manual_reset; 输出 load_enable, fault_latched
# 注意: 本逻辑需由 CTRL 固件或硬件实现; 当前 CAD 未包含此逻辑, 属接口缺口

V_LINE_LOW = 21.0
READY_CONFIRM_MS = 60.0
READY_TIMEOUT_MS = 200.0
HV_SAFE_V = 60.0

class StartupController:
    def __init__(self):
        self.state = 'IDLE'
        self.ready_cnt = 0.0
        self.timeout_cnt = 0.0
        self.fault_latched = False
        self.load_enable = False

    def tick(self, dt_ms, v_line, hv_ready, hv_bus, manual_reset=False):
        if manual_reset and self.fault_latched and hv_bus < HV_SAFE_V:
            self.fault_latched = False
            self.state = 'IDLE'
            self.ready_cnt = 0.0
            self.timeout_cnt = 0.0
            self.load_enable = False
        if self.fault_latched:
            self.load_enable = False
            return
        if self.state == 'IDLE':
            if v_line >= V_LINE_LOW and hv_ready:
                self.state = 'CONFIRM'
                self.ready_cnt = 0.0
                self.timeout_cnt = 0.0
        elif self.state == 'CONFIRM':
            if v_line < V_LINE_LOW or not hv_ready:
                self.state = 'IDLE'
                self.ready_cnt = 0.0
            else:
                self.ready_cnt += dt_ms
                self.timeout_cnt += dt_ms
                if self.ready_cnt >= READY_CONFIRM_MS:
                    self.state = 'LOADED'
                    self.load_enable = True
                elif self.timeout_cnt >= READY_TIMEOUT_MS:
                    self.state = 'FAULT'
                    self.fault_latched = True
                    self.load_enable = False
        elif self.state == 'LOADED':
            if v_line < V_LINE_LOW or not hv_ready:
                self.state = 'FAULT'
                self.fault_latched = True
                self.load_enable = False
        elif self.state == 'FAULT':
            self.load_enable = False
