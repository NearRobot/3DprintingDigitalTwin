"""
振动仿真模块。

实现二阶机械系统的仿真，计算系统对输入信号的响应。

核心：通过数值求解微分方程模拟系统动力学。

系统模型：
    m*ẍ + c*ẋ + k*x = F(t)
    
    传递函数形式：
    G(s) = ωn² / (s² + 2*ζ*ωn*s + ωn²)
    
    其中：
    - ωn = sqrt(k/m) 为自然频率
    - ζ = c/(2*sqrt(k*m)) 为阻尼比
"""

import numpy as np
from typing import Tuple, Dict
from scipy.integrate import odeint


class VibrationSystem:
    """
    二阶振动系统仿真器。
    
    模拟简化的3D打印机轴系统（X/Y/Z轴都可用此模型）。
    
    属性:
        omega_n: 自然频率 (rad/s)
        zeta: 阻尼比 (0-1)
        state: 当前系统状态 [位置, 速度]
    
    使用示例:
        >>> system = VibrationSystem(natural_freq=10.0, damping_ratio=0.05)
        >>> response = system.simulate(input_force, dt=0.001, duration=1.0)
    """
    
    def __init__(self, natural_freq: float, damping_ratio: float):
        """
        初始化振动系统。
        
        参数:
            natural_freq (float): 系统自然频率，单位rad/s
            damping_ratio (float): 阻尼比，范围[0, 1]
        """
        if natural_freq <= 0:
            raise ValueError("自然频率必须大于0")
        if not (0 <= damping_ratio <= 1):
            raise ValueError("阻尼比必须在[0, 1]范围内")
        
        self.omega_n = natural_freq
        self.zeta = damping_ratio
        
        # 初始状态 [位置, 速度]
        self.state = np.array([0.0, 0.0])
        
        # 计算阻尼振动频率
        if damping_ratio < 1:
            self.omega_d = natural_freq * np.sqrt(1 - damping_ratio ** 2)
        else:
            self.omega_d = 0
    
    def _state_derivative(self, state: np.ndarray, force: float) -> np.ndarray:
        """
        计算状态导数 (dx/dt = f(x, F))。
        
        对于二阶系统：
            ẋ = v
            v̇ = -2*ζ*ωn*v - ωn²*x + F
        
        参数:
            state (np.ndarray): 当前状态 [x, v]
            force (float): 输入力
        
        返回:
            np.ndarray: 状态导数 [ẋ, v̇]
        """
        x, v = state
        
        # 二阶系统的状态空间方程
        x_dot = v
        v_dot = (-2 * self.zeta * self.omega_n * v - 
                 self.omega_n ** 2 * x + force)
        
        return np.array([x_dot, v_dot])
    
    def simulate_step(self, force: float, dt: float) -> Tuple[float, float]:
        """
        执行单个时间步的仿真。
        
        使用欧拉法或更高阶方法更新系统状态。
        
        参数:
            force (float): 该时间步的输入力
            dt (float): 时间步长，单位秒
        
        返回:
            Tuple[float, float]: 更新后的 (位置, 速度)
        """
        # 使用RK2 (改进的欧拉法)以获得更好的精度
        k1 = self._state_derivative(self.state, force)
        k2 = self._state_derivative(self.state + 0.5 * dt * k1, force)
        
        self.state = self.state + dt * k2
        
        return self.state[0], self.state[1]
    
    def simulate(self, input_forces: np.ndarray, 
                 dt: float,
                 reset_state: bool = True) -> Dict[str, np.ndarray]:
        """
        仿真系统对输入力序列的响应。
        
        参数:
            input_forces (np.ndarray): 输入力序列，形状 (N,)
            dt (float): 时间步长，单位秒
            reset_state (bool): 是否在开始前重置状态
        
        返回:
            Dict[str, np.ndarray]: 包含以下键值对
                - 'position': 位置响应，形状 (N,)
                - 'velocity': 速度响应，形状 (N,)
                - 'acceleration': 加速度响应，形状 (N,)
                - 'time': 时间向量，形状 (N,)
        
        说明:
            加速度通过对速度求数值微分得到
        
        使用示例:
            >>> system = VibrationSystem(10.0, 0.05)
            >>> forces = np.sin(10 * np.linspace(0, 1, 1000))
            >>> response = system.simulate(forces, dt=0.001)
            >>> position = response['position']
        """
        if reset_state:
            self.state = np.array([0.0, 0.0])
        
        n = len(input_forces)
        positions = np.zeros(n)
        velocities = np.zeros(n)
        time_vector = np.arange(n) * dt
        
        for i, force in enumerate(input_forces):
            pos, vel = self.simulate_step(force, dt)
            positions[i] = pos
            velocities[i] = vel
        
        # 计算加速度（数值微分）
        accelerations = np.gradient(velocities, dt)
        
        return {
            'position': positions,
            'velocity': velocities,
            'acceleration': accelerations,
            'time': time_vector,
        }
    
    def reset(self):
        """重置系统状态到初值。"""
        self.state = np.array([0.0, 0.0])
    
    def get_parameters(self) -> Dict[str, float]:
        """获取系统参数。"""
        return {
            'natural_frequency': self.omega_n,
            'damping_ratio': self.zeta,
            'damped_frequency': self.omega_d,
        }


def simulate_system_response(input_signal: np.ndarray,
                            natural_frequency: float,
                            damping_ratio: float,
                            dt: float) -> Dict[str, np.ndarray]:
    """
    快速仿真函数：计算系统对输入信号的响应。
    
    是VibrationSystem.simulate()的便利封装。
    
    参数:
        input_signal (np.ndarray): 输入信号序列
        natural_frequency (float): 系统自然频率 (rad/s)
        damping_ratio (float): 系统阻尼比
        dt (float): 时间步长 (秒)
    
    返回:
        Dict[str, np.ndarray]: 包含位置、速度、加速度、时间的字典
    
    使用示例:
        >>> input_force = np.sin(np.linspace(0, 10*np.pi, 1000))
        >>> response = simulate_system_response(
        ...     input_force, 
        ...     natural_frequency=10.0,
        ...     damping_ratio=0.05,
        ...     dt=0.001
        ... )
    """
    system = VibrationSystem(natural_frequency, damping_ratio)
    return system.simulate(input_signal, dt)


def compare_with_without_shaping(original_trajectory: np.ndarray,
                                 shaped_trajectory: np.ndarray,
                                 natural_frequency: float,
                                 damping_ratio: float,
                                 dt: float) -> Dict[str, Dict]:
    """
    对比有无整形时的系统响应。
    
    参数:
        original_trajectory (np.ndarray): 原始输入轨迹
        shaped_trajectory (np.ndarray): 整形后的输入轨迹
        natural_frequency (float): 系统自然频率
        damping_ratio (float): 系统阻尼比
        dt (float): 时间步长
    
    返回:
        Dict[str, Dict]: 包含'original'和'shaped'两个字典，
                        每个字典包含系统响应
    
    使用示例:
        >>> import numpy as np
        >>> from control.input_shaping import InputShaper
        >>> from control.signal_processing import generate_impulse_train
        >>> 
        >>> # 生成轨迹
        >>> traj = np.ones(100)
        >>> 
        >>> # 整形
        >>> shaper = InputShaper(10.0, 0.05)
        >>> times, amps = shaper.zvd_shaping()
        >>> shaper_signal = generate_impulse_train(times, amps, 0.1, 1000)
        >>> shaped_traj = np.convolve(traj, shaper_signal, mode='same')
        >>> 
        >>> # 仿真对比
        >>> comparison = compare_with_without_shaping(
        ...     traj, shaped_traj, 10.0, 0.05, 0.001
        ... )
    """
    response_original = simulate_system_response(
        original_trajectory, 
        natural_frequency, 
        damping_ratio, 
        dt
    )
    
    response_shaped = simulate_system_response(
        shaped_trajectory, 
        natural_frequency, 
        damping_ratio, 
        dt
    )
    
    return {
        'original': response_original,
        'shaped': response_shaped,
    }


def calculate_settling_time(signal: np.ndarray,
                           dt: float,
                           threshold: float = 0.02) -> float:
    """
    计算信号的稳定时间（settling time）。
    
    稳定时间定义为：信号偏离最终值不超过threshold的时刻。
    
    参数:
        signal (np.ndarray): 信号数组
        dt (float): 时间步长
        threshold (float): 稳定带宽（相对于最终值的百分比）
    
    返回:
        float: 稳定时间，单位秒
        
    说明:
        使用最后100个样本的平均值作为"最终值"
        这样可以处理信号不完全静止的情况
    """
    if len(signal) < 100:
        # 样本太少，无法可靠估计
        return None
    
    final_value = np.mean(signal[-100:])
    
    # 找到第一个进入稳定带的时刻
    for i in range(len(signal)):
        if np.abs(signal[i] - final_value) <= threshold * np.abs(final_value):
            # 检查后续是否始终在范围内
            if np.all(np.abs(signal[i:] - final_value) <= 
                     threshold * np.abs(final_value)):
                return i * dt
    
    return None  # 未稳定


def calculate_overshoot(signal: np.ndarray) -> float:
    """
    计算信号的超调量（overshoot）。
    
    定义：(peak_value - final_value) / final_value * 100%
    
    参数:
        signal (np.ndarray): 信号数组
    
    返回:
        float: 超调百分比
    
    说明:
        仅对阶跃响应有意义
    """
    if len(signal) < 100:
        return 0.0
    
    final_value = np.mean(signal[-100:])
    
    if final_value == 0:
        return 0.0
    
    peak_value = np.max(signal)
    
    overshoot = (peak_value - final_value) / np.abs(final_value) * 100
    
    return max(0, overshoot)  # 不存在负超调


def calculate_rise_time(signal: np.ndarray,
                       dt: float,
                       lower_threshold: float = 0.1,
                       upper_threshold: float = 0.9) -> float:
    """
    计算信号的上升时间（rise time）。
    
    定义：从达到最终值lower_threshold%到upper_threshold%的时间。
    
    参数:
        signal (np.ndarray): 信号数组
        dt (float): 时间步长
        lower_threshold (float): 下限阈值（相对于最终值的百分比）
        upper_threshold (float): 上限阈值
    
    返回:
        float: 上升时间，单位秒
    """
    if len(signal) < 100:
        return None
    
    final_value = np.mean(signal[-100:])
    
    if final_value == 0:
        return None
    
    lower_level = final_value * lower_threshold
    upper_level = final_value * upper_threshold
    
    # 找到达到下限的时刻
    idx_lower = None
    for i in range(len(signal)):
        if signal[i] >= lower_level:
            idx_lower = i
            break
    
    if idx_lower is None:
        return None
    
    # 找到达到上限的时刻
    idx_upper = None
    for i in range(idx_lower, len(signal)):
        if signal[i] >= upper_level:
            idx_upper = i
            break
    
    if idx_upper is None:
        return None
    
    return (idx_upper - idx_lower) * dt


def energy_of_signal(signal: np.ndarray, dt: float) -> float:
    """
    计算信号的能量（积分平方）。
    
    参数:
        signal (np.ndarray): 信号数组
        dt (float): 时间步长
    
    返回:
        float: 信号能量
    """
    return np.sum(signal ** 2) * dt
