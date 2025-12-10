"""
振动动力学模块

本模块提供振动系统的建模和仿真功能，用于演示Input Shaping的效果。
包含二阶欠阻尼系统的时域和频域分析。

主要功能：
1. VibrationSystem类：振动系统建模
2. 时域响应：阶跃响应、脉冲响应
3. 频域分析：频率响应、FFT分析
4. 运动仿真：模拟Input Shaping的实际效果

物理模型：
    二阶线性振动系统：
    m * x'' + c * x' + k * x = F(t)
    
    其中：
    - m: 质量
    - c: 阻尼系数
    - k: 刚度
    - F(t): 外力输入
    
    标准形式：
    x'' + 2*zeta*omega_n*x' + omega_n^2*x = omega_n^2*u(t)
"""

import numpy as np
from typing import Tuple, Optional, List, Dict
from scipy import signal as scipy_signal
from scipy.integrate import odeint


class VibrationSystem:
    """
    二阶振动系统模型
    
    模拟具有单一共振频率的欠阻尼振动系统。
    用于演示Input Shaping对振动抑制的效果。
    
    系统方程（标准二阶形式）：
        x'' + 2*zeta*omega_n*x' + omega_n^2*x = omega_n^2*u(t)
    
    属性:
        natural_frequency: 固有频率 (Hz)
        damping_ratio: 阻尼比
        omega_n: 无阻尼固有角频率 (rad/s)
        omega_d: 阻尼固有角频率 (rad/s)
    """
    
    def __init__(
        self, 
        natural_frequency: float, 
        damping_ratio: float = 0.05
    ):
        """
        初始化振动系统
        
        参数:
            natural_frequency: 固有频率 (Hz)
            damping_ratio: 阻尼比 (0 < zeta < 1 为欠阻尼)
            
        异常:
            ValueError: 参数超出有效范围
        """
        if natural_frequency <= 0:
            raise ValueError(f"固有频率必须大于0，当前值: {natural_frequency}")
        if damping_ratio < 0:
            raise ValueError(f"阻尼比不能为负数，当前值: {damping_ratio}")
        
        self.natural_frequency = natural_frequency
        self.damping_ratio = damping_ratio
        
        # 计算角频率
        self.omega_n = 2 * np.pi * natural_frequency
        self.omega_d = self.omega_n * np.sqrt(1 - damping_ratio**2)
        
        # 振动周期
        self.T_n = 1 / natural_frequency
        self.T_d = 2 * np.pi / self.omega_d if self.omega_d > 0 else float('inf')
        
        # 创建状态空间模型
        # 状态向量: [x, x']
        # x' = v
        # v' = -2*zeta*omega_n*v - omega_n^2*x + omega_n^2*u
        self._create_state_space()
    
    def _create_state_space(self) -> None:
        """
        创建状态空间表示
        
        状态方程：
        [x']   [    0        1    ] [x]   [   0    ]
        [v'] = [-omega_n^2  -2zw_n] [v] + [omega_n^2] * u
        
        输出方程：
        y = [1  0] * [x; v]
        """
        omega_n = self.omega_n
        zeta = self.damping_ratio
        
        # 状态矩阵 A
        self.A = np.array([
            [0, 1],
            [-omega_n**2, -2*zeta*omega_n]
        ])
        
        # 输入矩阵 B
        self.B = np.array([[0], [omega_n**2]])
        
        # 输出矩阵 C (输出位置)
        self.C = np.array([[1, 0]])
        
        # 直通矩阵 D
        self.D = np.array([[0]])
        
        # 创建scipy传递函数对象
        # 传递函数: omega_n^2 / (s^2 + 2*zeta*omega_n*s + omega_n^2)
        self.num = [omega_n**2]
        self.den = [1, 2*zeta*omega_n, omega_n**2]
        self.transfer_function = scipy_signal.TransferFunction(self.num, self.den)
    
    def step_response(
        self, 
        t_final: float = None, 
        dt: float = 0.001
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算单位阶跃响应
        
        参数:
            t_final: 仿真终止时间，默认为5个周期
            dt: 采样间隔
            
        返回:
            (time, response): 时间数组和响应数组
            
        示例:
            >>> system = VibrationSystem(30.0, 0.05)
            >>> t, y = system.step_response()
        """
        if t_final is None:
            t_final = 5 * self.T_n
        
        time = np.arange(0, t_final, dt)
        t_out, response = scipy_signal.step(
            (self.num, self.den), T=time
        )
        
        return t_out, response
    
    def impulse_response(
        self, 
        t_final: float = None, 
        dt: float = 0.001
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算单位脉冲响应
        
        参数:
            t_final: 仿真终止时间
            dt: 采样间隔
            
        返回:
            (time, response): 时间数组和响应数组
        """
        if t_final is None:
            t_final = 5 * self.T_n
        
        time = np.arange(0, t_final, dt)
        t_out, response = scipy_signal.impulse(
            (self.num, self.den), T=time
        )
        
        return t_out, response
    
    def frequency_response(
        self, 
        freq_range: Tuple[float, float] = None,
        num_points: int = 1000
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        计算频率响应
        
        参数:
            freq_range: 频率范围 (f_min, f_max)，默认 (0.1*fn, 10*fn)
            num_points: 频率采样点数
            
        返回:
            (frequencies, magnitude, phase): 频率、幅度(dB)、相位(度)
        """
        if freq_range is None:
            freq_range = (0.1 * self.natural_frequency, 
                         10 * self.natural_frequency)
        
        # 转换为角频率
        omega = np.logspace(
            np.log10(2*np.pi*freq_range[0]),
            np.log10(2*np.pi*freq_range[1]),
            num_points
        )
        
        # 计算频率响应
        w, H = scipy_signal.freqs(self.num, self.den, omega)
        
        # 转换为Hz
        frequencies = w / (2 * np.pi)
        
        # 计算幅度和相位
        magnitude = 20 * np.log10(np.abs(H))
        phase = np.angle(H, deg=True)
        
        return frequencies, magnitude, phase
    
    def simulate_motion(
        self, 
        time: np.ndarray, 
        input_signal: np.ndarray,
        initial_state: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        模拟系统在给定输入下的运动
        
        参数:
            time: 时间数组
            input_signal: 输入信号（力或位置指令）
            initial_state: 初始状态 [x0, v0]，默认为 [0, 0]
            
        返回:
            (position, velocity, acceleration): 位置、速度、加速度数组
            
        示例:
            >>> system = VibrationSystem(30.0, 0.05)
            >>> t = np.linspace(0, 1, 1000)
            >>> u = np.ones_like(t)  # 阶跃输入
            >>> pos, vel, acc = system.simulate_motion(t, u)
        """
        if initial_state is None:
            initial_state = np.array([0.0, 0.0])
        
        # 使用 scipy.signal.lsim 进行仿真
        sys = scipy_signal.StateSpace(self.A, self.B, self.C, self.D)
        
        # 运行仿真
        t_out, y_out, x_out = scipy_signal.lsim(
            sys, U=input_signal, T=time, X0=initial_state
        )
        
        # 从状态中提取位置和速度
        position = x_out[:, 0]
        velocity = x_out[:, 1]
        
        # 计算加速度
        dt = time[1] - time[0] if len(time) > 1 else 0.001
        acceleration = np.gradient(velocity, dt)
        
        return position, velocity, acceleration
    
    def compute_residual_vibration(
        self, 
        time: np.ndarray, 
        position: np.ndarray,
        steady_state: float = None
    ) -> Tuple[np.ndarray, float, float]:
        """
        计算残余振动
        
        参数:
            time: 时间数组
            position: 位置响应数组
            steady_state: 稳态值，默认为最后10%数据的平均值
            
        返回:
            (residual, peak_amplitude, settling_time): 
                残余振动、峰值幅度、稳定时间
        """
        if steady_state is None:
            # 估计稳态值
            steady_state = np.mean(position[-len(position)//10:])
        
        # 计算残余振动
        residual = position - steady_state
        
        # 计算峰值幅度
        peak_amplitude = np.max(np.abs(residual))
        
        # 计算稳定时间（2%准则）
        threshold = 0.02 * np.abs(steady_state) if steady_state != 0 else 0.02 * peak_amplitude
        settled = np.abs(residual) < threshold
        
        # 找到最后一次超出阈值的时间
        settling_time = time[-1]
        for i in range(len(time)-1, -1, -1):
            if not settled[i]:
                settling_time = time[i]
                break
        
        return residual, peak_amplitude, settling_time
    
    def compute_fft(
        self, 
        time: np.ndarray, 
        signal: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算信号的FFT频谱
        
        参数:
            time: 时间数组
            signal: 信号数组
            
        返回:
            (frequencies, magnitude): 频率和幅度数组
        """
        # 采样参数
        dt = time[1] - time[0]
        n = len(signal)
        
        # 计算FFT
        fft_result = np.fft.fft(signal)
        frequencies = np.fft.fftfreq(n, dt)
        
        # 只取正频率部分
        positive_freq_idx = frequencies >= 0
        frequencies = frequencies[positive_freq_idx]
        magnitude = np.abs(fft_result[positive_freq_idx]) * 2 / n
        
        return frequencies, magnitude
    
    def analyze_vibration_suppression(
        self, 
        time: np.ndarray,
        unshaped_input: np.ndarray,
        shaped_input: np.ndarray
    ) -> Dict:
        """
        分析振动抑制效果
        
        比较未整形和整形输入的振动响应。
        
        参数:
            time: 时间数组
            unshaped_input: 未整形的输入信号
            shaped_input: 整形后的输入信号
            
        返回:
            包含分析结果的字典
        """
        # 模拟两种情况
        pos_unshaped, vel_unshaped, _ = self.simulate_motion(time, unshaped_input)
        pos_shaped, vel_shaped, _ = self.simulate_motion(time, shaped_input)
        
        # 计算残余振动
        _, peak_unshaped, settling_unshaped = self.compute_residual_vibration(
            time, pos_unshaped
        )
        _, peak_shaped, settling_shaped = self.compute_residual_vibration(
            time, pos_shaped
        )
        
        # 计算FFT
        freq_unshaped, mag_unshaped = self.compute_fft(time, pos_unshaped)
        freq_shaped, mag_shaped = self.compute_fft(time, pos_shaped)
        
        # 在共振频率处的衰减
        fn_idx = np.argmin(np.abs(freq_unshaped - self.natural_frequency))
        attenuation_at_fn = (mag_unshaped[fn_idx] - mag_shaped[fn_idx]) / mag_unshaped[fn_idx]
        
        return {
            'position_unshaped': pos_unshaped,
            'position_shaped': pos_shaped,
            'velocity_unshaped': vel_unshaped,
            'velocity_shaped': vel_shaped,
            'peak_vibration_unshaped': peak_unshaped,
            'peak_vibration_shaped': peak_shaped,
            'settling_time_unshaped': settling_unshaped,
            'settling_time_shaped': settling_shaped,
            'vibration_reduction_percent': (peak_unshaped - peak_shaped) / peak_unshaped * 100,
            'attenuation_at_resonance': attenuation_at_fn * 100,
            'fft_frequencies': freq_unshaped,
            'fft_magnitude_unshaped': mag_unshaped,
            'fft_magnitude_shaped': mag_shaped
        }
    
    def __repr__(self) -> str:
        """返回系统的字符串表示"""
        return (f"VibrationSystem(fn={self.natural_frequency:.2f}Hz, "
                f"zeta={self.damping_ratio:.4f})")


class MultiModeVibrationSystem:
    """
    多模态振动系统
    
    模拟具有多个共振频率的复杂振动系统。
    
    属性:
        frequencies: 各模态的固有频率列表
        damping_ratios: 各模态的阻尼比列表
        mode_weights: 各模态的权重（贡献比例）
    """
    
    def __init__(
        self,
        frequencies: List[float],
        damping_ratios: List[float] = None,
        mode_weights: List[float] = None
    ):
        """
        初始化多模态振动系统
        
        参数:
            frequencies: 各模态固有频率列表 (Hz)
            damping_ratios: 各模态阻尼比列表，默认全为0.05
            mode_weights: 各模态权重列表，默认相等
        """
        self.frequencies = list(frequencies)
        self.num_modes = len(frequencies)
        
        # 处理阻尼比
        if damping_ratios is None:
            self.damping_ratios = [0.05] * self.num_modes
        else:
            if len(damping_ratios) != self.num_modes:
                raise ValueError("阻尼比列表长度必须与频率列表相同")
            self.damping_ratios = list(damping_ratios)
        
        # 处理模态权重
        if mode_weights is None:
            self.mode_weights = [1.0 / self.num_modes] * self.num_modes
        else:
            if len(mode_weights) != self.num_modes:
                raise ValueError("模态权重列表长度必须与频率列表相同")
            # 归一化权重
            total = sum(mode_weights)
            self.mode_weights = [w / total for w in mode_weights]
        
        # 创建各单模态系统
        self.single_systems = []
        for freq, zeta in zip(self.frequencies, self.damping_ratios):
            system = VibrationSystem(freq, zeta)
            self.single_systems.append(system)
    
    def simulate_motion(
        self, 
        time: np.ndarray, 
        input_signal: np.ndarray,
        initial_state: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        模拟多模态系统的运动
        
        将各模态的响应按权重叠加。
        
        参数:
            time: 时间数组
            input_signal: 输入信号
            initial_state: 初始状态（未使用，为接口兼容）
            
        返回:
            (position, velocity, acceleration): 组合响应
        """
        total_position = np.zeros(len(time))
        total_velocity = np.zeros(len(time))
        total_acceleration = np.zeros(len(time))
        
        for system, weight in zip(self.single_systems, self.mode_weights):
            pos, vel, acc = system.simulate_motion(time, input_signal)
            total_position += weight * pos
            total_velocity += weight * vel
            total_acceleration += weight * acc
        
        return total_position, total_velocity, total_acceleration
    
    def step_response(
        self, 
        t_final: float = None, 
        dt: float = 0.001
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算组合阶跃响应
        
        参数:
            t_final: 仿真终止时间
            dt: 采样间隔
            
        返回:
            (time, response): 时间和组合响应
        """
        if t_final is None:
            # 使用最低频率的5个周期
            t_final = 5 / min(self.frequencies)
        
        time = np.arange(0, t_final, dt)
        input_signal = np.ones_like(time)
        
        position, _, _ = self.simulate_motion(time, input_signal)
        
        return time, position
    
    def frequency_response(
        self, 
        freq_range: Tuple[float, float] = None,
        num_points: int = 1000
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        计算组合频率响应
        
        参数:
            freq_range: 频率范围
            num_points: 采样点数
            
        返回:
            (frequencies, magnitude, phase): 频率响应
        """
        if freq_range is None:
            freq_range = (0.5 * min(self.frequencies),
                         2 * max(self.frequencies))
        
        frequencies = np.logspace(
            np.log10(freq_range[0]),
            np.log10(freq_range[1]),
            num_points
        )
        
        omega = 2 * np.pi * frequencies
        
        # 计算组合频率响应
        H_total = np.zeros(num_points, dtype=complex)
        
        for system, weight in zip(self.single_systems, self.mode_weights):
            _, H = scipy_signal.freqs(system.num, system.den, omega)
            H_total += weight * H
        
        magnitude = 20 * np.log10(np.abs(H_total))
        phase = np.angle(H_total, deg=True)
        
        return frequencies, magnitude, phase
    
    def __repr__(self) -> str:
        """返回系统的字符串表示"""
        freq_str = ", ".join([f"{f:.1f}Hz" for f in self.frequencies])
        return f"MultiModeVibrationSystem(frequencies=[{freq_str}])"


def create_vibration_system(
    natural_frequency: float,
    damping_ratio: float = 0.05
) -> VibrationSystem:
    """
    创建振动系统的便捷函数
    
    参数:
        natural_frequency: 固有频率 (Hz)
        damping_ratio: 阻尼比
        
    返回:
        VibrationSystem实例
    """
    return VibrationSystem(natural_frequency, damping_ratio)


def create_multimode_system(
    frequencies: List[float],
    damping_ratios: List[float] = None,
    mode_weights: List[float] = None
) -> MultiModeVibrationSystem:
    """
    创建多模态振动系统的便捷函数
    
    参数:
        frequencies: 频率列表
        damping_ratios: 阻尼比列表
        mode_weights: 模态权重列表
        
    返回:
        MultiModeVibrationSystem实例
    """
    return MultiModeVibrationSystem(frequencies, damping_ratios, mode_weights)


def compute_vibration_metrics(
    time: np.ndarray,
    response: np.ndarray,
    steady_state: float = None
) -> Dict:
    """
    计算振动性能指标
    
    参数:
        time: 时间数组
        response: 响应数组
        steady_state: 稳态值
        
    返回:
        包含各项指标的字典
    """
    if steady_state is None:
        steady_state = np.mean(response[-len(response)//10:])
    
    # 残余振动
    residual = response - steady_state
    
    # 峰值
    overshoot = np.max(response) - steady_state
    undershoot = steady_state - np.min(response)
    peak_vibration = np.max(np.abs(residual))
    
    # 稳定时间 (2% 准则)
    threshold = 0.02 * np.abs(steady_state) if steady_state != 0 else 0.02
    settled = np.abs(residual) < threshold
    
    settling_time = time[-1]
    for i in range(len(time)-1, -1, -1):
        if not settled[i]:
            settling_time = time[i]
            break
    
    # RMS振动
    rms_vibration = np.sqrt(np.mean(residual**2))
    
    return {
        'steady_state': steady_state,
        'overshoot': overshoot,
        'overshoot_percent': overshoot / steady_state * 100 if steady_state != 0 else 0,
        'undershoot': undershoot,
        'peak_vibration': peak_vibration,
        'settling_time': settling_time,
        'rms_vibration': rms_vibration
    }
