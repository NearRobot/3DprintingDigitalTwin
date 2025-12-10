"""
信号处理模块 - Input Shaping信号整形器

本模块提供统一的信号整形接口，将Input Shaping算法应用于各种运动轨迹。
支持梯形速度曲线、正弦轨迹、任意轨迹等多种输入类型的整形处理。

主要功能：
1. InputShaper类：统一的整形接口
2. 轨迹整形：对输入轨迹进行脉冲卷积
3. 电机指令生成：生成整形后的步进电机控制指令
4. 脉冲响应计算：分析整形效果

使用示例：
    from utils.signal_shaper import InputShaper
    from utils.input_shaping import ZVDShaper
    
    # 创建整形器
    algorithm = ZVDShaper(natural_frequency=30.0, damping_ratio=0.05)
    shaper = InputShaper(algorithm)
    
    # 整形轨迹
    shaped_trajectory = shaper.shape_trajectory(time, position)
"""

import numpy as np
from typing import List, Tuple, Optional, Union, Dict, Callable
from scipy import signal as scipy_signal

from .input_shaping import (
    InputShapingAlgorithm, 
    ZVShaper, 
    ZVDShaper, 
    ZVDDShaper,
    MultiModeShaper,
    create_shaper
)


class InputShaper:
    """
    输入整形器类
    
    提供统一的接口将Input Shaping算法应用于各种运动信号。
    支持位置、速度、加速度轨迹的整形，以及脉冲响应计算。
    
    属性:
        algorithm: Input Shaping算法实例
        pulse_times: 脉冲时间数组
        pulse_amplitudes: 脉冲幅度数组
        
    示例:
        >>> from utils.input_shaping import ZVDShaper
        >>> algorithm = ZVDShaper(30.0, 0.05)
        >>> shaper = InputShaper(algorithm)
        >>> shaped_pos = shaper.shape_trajectory(time, position)
    """
    
    def __init__(
        self, 
        algorithm: Union[InputShapingAlgorithm, MultiModeShaper, str] = None,
        natural_frequency: float = 30.0,
        damping_ratio: float = 0.0,
        shaper_type: str = 'ZVD'
    ):
        """
        初始化输入整形器
        
        参数:
            algorithm: Input Shaping算法实例，或 None 自动创建
            natural_frequency: 固有频率 (Hz)，当algorithm为None时使用
            damping_ratio: 阻尼比，当algorithm为None时使用
            shaper_type: 整形器类型，当algorithm为None时使用
            
        示例:
            # 方式1：传入算法实例
            >>> shaper = InputShaper(ZVDShaper(30.0, 0.05))
            
            # 方式2：自动创建算法
            >>> shaper = InputShaper(natural_frequency=30.0, shaper_type='ZVD')
        """
        # 根据输入创建或使用算法
        if algorithm is None:
            self.algorithm = create_shaper(shaper_type, natural_frequency, damping_ratio)
        elif isinstance(algorithm, str):
            self.algorithm = create_shaper(algorithm, natural_frequency, damping_ratio)
        else:
            self.algorithm = algorithm
        
        # 缓存脉冲参数
        self.pulse_times = self.algorithm.get_pulse_times()
        self.pulse_amplitudes = self.algorithm.get_pulse_amplitudes()
        self.num_pulses = len(self.pulse_times)
        self.total_duration = self.algorithm.get_total_duration()
    
    def shape_trajectory(
        self, 
        time: np.ndarray, 
        trajectory: np.ndarray,
        method: str = 'convolution'
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        对输入轨迹进行整形
        
        将输入轨迹与整形脉冲序列进行卷积，生成整形后的轨迹。
        整形后的轨迹会延长，延长时间等于整形器的总持续时间。
        
        参数:
            time: 时间数组 (秒)
            trajectory: 输入轨迹（位置、速度或加速度）
            method: 整形方法 ('convolution' 或 'superposition')
            
        返回:
            (shaped_time, shaped_trajectory): 整形后的时间和轨迹数组
            
        示例:
            >>> time = np.linspace(0, 1, 1000)
            >>> position = np.sin(2 * np.pi * time)
            >>> shaped_time, shaped_pos = shaper.shape_trajectory(time, position)
        """
        if method == 'convolution':
            return self._shape_by_convolution(time, trajectory)
        elif method == 'superposition':
            return self._shape_by_superposition(time, trajectory)
        else:
            raise ValueError(f"不支持的整形方法: {method}")
    
    def _shape_by_convolution(
        self, 
        time: np.ndarray, 
        trajectory: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        通过卷积实现轨迹整形
        
        参数:
            time: 时间数组
            trajectory: 输入轨迹
            
        返回:
            整形后的时间和轨迹
        """
        # 计算采样间隔
        dt = time[1] - time[0] if len(time) > 1 else 0.001
        
        # 将脉冲序列离散化为相同采样率的序列
        # 计算脉冲序列需要的采样点数
        pulse_duration = self.total_duration
        num_pulse_samples = max(1, int(np.ceil(pulse_duration / dt)) + 1)
        
        # 创建离散脉冲序列
        pulse_sequence = np.zeros(num_pulse_samples)
        for t_pulse, amp in zip(self.pulse_times, self.pulse_amplitudes):
            idx = int(round(t_pulse / dt))
            if 0 <= idx < num_pulse_samples:
                pulse_sequence[idx] += amp
        
        # 对轨迹进行卷积
        # 使用 'full' 模式获取完整卷积结果
        shaped_trajectory = np.convolve(trajectory, pulse_sequence, mode='full')
        
        # 归一化（乘以dt来抵消离散卷积的放大效应，但脉冲幅度已归一化）
        # shaped_trajectory *= dt  # 通常不需要，因为脉冲是离散的
        
        # 创建整形后的时间数组
        new_length = len(shaped_trajectory)
        shaped_time = np.arange(new_length) * dt + time[0]
        
        return shaped_time, shaped_trajectory
    
    def _shape_by_superposition(
        self, 
        time: np.ndarray, 
        trajectory: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        通过叠加实现轨迹整形（更直观的方法）
        
        每个整形脉冲对应一个延迟和缩放的原始轨迹副本。
        
        参数:
            time: 时间数组
            trajectory: 输入轨迹
            
        返回:
            整形后的时间和轨迹
        """
        dt = time[1] - time[0] if len(time) > 1 else 0.001
        
        # 计算整形后的总长度
        extra_samples = int(np.ceil(self.total_duration / dt))
        new_length = len(trajectory) + extra_samples
        
        # 初始化整形后的轨迹
        shaped_trajectory = np.zeros(new_length)
        
        # 对每个脉冲进行叠加
        for t_pulse, amp in zip(self.pulse_times, self.pulse_amplitudes):
            # 计算延迟的采样点数
            delay_samples = int(round(t_pulse / dt))
            
            # 将缩放后的原始轨迹叠加到相应位置
            start_idx = delay_samples
            end_idx = start_idx + len(trajectory)
            
            if end_idx <= new_length:
                shaped_trajectory[start_idx:end_idx] += amp * trajectory
            else:
                # 处理边界情况
                valid_len = new_length - start_idx
                shaped_trajectory[start_idx:] += amp * trajectory[:valid_len]
        
        # 创建时间数组
        shaped_time = np.arange(new_length) * dt + time[0]
        
        return shaped_time, shaped_trajectory
    
    def convolve_with_input(
        self, 
        input_signal: np.ndarray, 
        dt: float
    ) -> np.ndarray:
        """
        将整形脉冲序列与输入信号进行卷积
        
        这是最基本的整形操作，适用于任意输入信号。
        
        参数:
            input_signal: 输入信号数组
            dt: 采样间隔 (秒)
            
        返回:
            卷积后的信号
            
        示例:
            >>> step_input = np.ones(1000)
            >>> shaped_output = shaper.convolve_with_input(step_input, dt=0.001)
        """
        # 创建离散脉冲序列
        pulse_duration = self.total_duration
        num_pulse_samples = max(1, int(np.ceil(pulse_duration / dt)) + 1)
        
        pulse_sequence = np.zeros(num_pulse_samples)
        for t_pulse, amp in zip(self.pulse_times, self.pulse_amplitudes):
            idx = int(round(t_pulse / dt))
            if 0 <= idx < num_pulse_samples:
                pulse_sequence[idx] += amp
        
        # 执行卷积
        output_signal = np.convolve(input_signal, pulse_sequence, mode='full')
        
        return output_signal
    
    def get_shaped_commands(
        self, 
        command_times: np.ndarray, 
        command_values: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        获取整形后的电机指令
        
        将离散的运动指令转换为整形后的指令序列。
        
        参数:
            command_times: 指令时间点数组
            command_values: 指令值数组（如位置、速度）
            
        返回:
            (shaped_times, shaped_values): 整形后的指令时间和值
            
        示例:
            >>> cmd_times = np.array([0, 0.5, 1.0])
            >>> cmd_values = np.array([0, 50, 100])  # mm
            >>> shaped_t, shaped_v = shaper.get_shaped_commands(cmd_times, cmd_values)
        """
        # 为每个原始指令生成整形后的脉冲序列
        shaped_times = []
        shaped_values = []
        
        for cmd_t, cmd_v in zip(command_times, command_values):
            for pulse_t, pulse_a in zip(self.pulse_times, self.pulse_amplitudes):
                shaped_times.append(cmd_t + pulse_t)
                shaped_values.append(cmd_v * pulse_a)
        
        # 排序并合并
        shaped_times = np.array(shaped_times)
        shaped_values = np.array(shaped_values)
        
        sort_idx = np.argsort(shaped_times)
        shaped_times = shaped_times[sort_idx]
        shaped_values = shaped_values[sort_idx]
        
        return shaped_times, shaped_values
    
    def shape_step_command(
        self, 
        step_amplitude: float, 
        dt: float = 0.001,
        duration: float = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        整形阶跃指令
        
        将单位阶跃指令转换为整形后的阶跃序列。
        
        参数:
            step_amplitude: 阶跃幅度
            dt: 采样间隔 (秒)
            duration: 总持续时间，默认为整形器持续时间的2倍
            
        返回:
            (time, shaped_step): 时间和整形后的阶跃响应
        """
        if duration is None:
            duration = self.total_duration * 2
        
        num_samples = int(duration / dt)
        time = np.arange(num_samples) * dt
        
        # 创建整形后的阶跃
        shaped_step = np.zeros(num_samples)
        
        for pulse_t, pulse_a in zip(self.pulse_times, self.pulse_amplitudes):
            idx_start = int(round(pulse_t / dt))
            if idx_start < num_samples:
                shaped_step[idx_start:] += pulse_a * step_amplitude
        
        return time, shaped_step
    
    def get_impulse_response(
        self, 
        dt: float = 0.001, 
        duration: float = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        获取整形器的脉冲响应
        
        返回整形器在时域的脉冲响应，用于可视化和分析。
        
        参数:
            dt: 采样间隔 (秒)
            duration: 持续时间，默认为整形器持续时间的1.5倍
            
        返回:
            (time, impulse_response): 时间和脉冲响应数组
        """
        if duration is None:
            duration = self.total_duration * 1.5
        
        num_samples = int(duration / dt) + 1
        time = np.arange(num_samples) * dt
        impulse_response = np.zeros(num_samples)
        
        for pulse_t, pulse_a in zip(self.pulse_times, self.pulse_amplitudes):
            idx = int(round(pulse_t / dt))
            if 0 <= idx < num_samples:
                impulse_response[idx] = pulse_a / dt  # 归一化为连续脉冲
        
        return time, impulse_response
    
    def get_frequency_response(
        self, 
        freq_range: Tuple[float, float] = None,
        num_points: int = 200
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        获取整形器的频率响应
        
        计算整形器在频域的响应特性。
        
        参数:
            freq_range: 频率范围 (f_min, f_max)
            num_points: 采样点数
            
        返回:
            (frequencies, magnitude, phase): 频率、幅度和相位数组
        """
        if freq_range is None:
            # 默认范围覆盖自然频率附近
            fn = getattr(self.algorithm, 'natural_frequency', 30.0)
            if hasattr(self.algorithm, 'frequencies'):
                fn = np.mean(self.algorithm.frequencies)
            freq_range = (0.1 * fn, 2.0 * fn)
        
        frequencies = np.linspace(freq_range[0], freq_range[1], num_points)
        
        magnitude = np.zeros(num_points)
        phase = np.zeros(num_points)
        
        for i, freq in enumerate(frequencies):
            omega = 2 * np.pi * freq
            
            # 计算复数响应
            # H(omega) = sum(Ai * exp(-j*omega*ti))
            real_part = np.sum(self.pulse_amplitudes * np.cos(omega * self.pulse_times))
            imag_part = -np.sum(self.pulse_amplitudes * np.sin(omega * self.pulse_times))
            
            magnitude[i] = np.sqrt(real_part**2 + imag_part**2)
            phase[i] = np.arctan2(imag_part, real_part)
        
        return frequencies, magnitude, phase
    
    def get_info(self) -> Dict:
        """
        获取整形器信息
        
        返回:
            包含整形器详细信息的字典
        """
        return {
            'algorithm_type': self.algorithm.__class__.__name__,
            'num_pulses': self.num_pulses,
            'total_duration': self.total_duration,
            'pulse_times': self.pulse_times.tolist(),
            'pulse_amplitudes': self.pulse_amplitudes.tolist(),
            'amplitude_sum': np.sum(self.pulse_amplitudes)
        }
    
    def __repr__(self) -> str:
        """返回整形器的字符串表示"""
        return (f"InputShaper(algorithm={self.algorithm.__class__.__name__}, "
                f"pulses={self.num_pulses}, duration={self.total_duration:.4f}s)")


class TrajectoryGenerator:
    """
    轨迹生成器
    
    生成常用的运动轨迹，用于Input Shaping演示和测试。
    """
    
    @staticmethod
    def generate_trapezoidal_velocity(
        distance: float,
        max_velocity: float,
        acceleration: float,
        dt: float = 0.001
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        生成梯形速度曲线轨迹
        
        标准的点到点运动，包含加速、匀速、减速三个阶段。
        
        参数:
            distance: 总行程 (单位自定义，如mm)
            max_velocity: 最大速度
            acceleration: 加速度
            dt: 采样间隔 (秒)
            
        返回:
            (time, position, velocity, acceleration): 时间、位置、速度、加速度数组
            
        示例:
            >>> t, pos, vel, acc = TrajectoryGenerator.generate_trapezoidal_velocity(
            ...     distance=100, max_velocity=50, acceleration=200, dt=0.001
            ... )
        """
        # 计算加速时间
        t_acc = max_velocity / acceleration
        
        # 计算加速阶段行程
        d_acc = 0.5 * acceleration * t_acc**2
        
        # 检查是否能达到最大速度
        if 2 * d_acc > distance:
            # 三角形速度曲线（无匀速段）
            t_acc = np.sqrt(distance / acceleration)
            t_const = 0
            actual_max_vel = acceleration * t_acc
        else:
            # 梯形速度曲线
            d_const = distance - 2 * d_acc
            t_const = d_const / max_velocity
            actual_max_vel = max_velocity
        
        # 总时间
        t_total = 2 * t_acc + t_const
        
        # 生成时间数组
        num_samples = int(np.ceil(t_total / dt)) + 1
        time = np.arange(num_samples) * dt
        
        # 初始化数组
        position = np.zeros(num_samples)
        velocity = np.zeros(num_samples)
        acc_array = np.zeros(num_samples)
        
        for i, t in enumerate(time):
            if t <= t_acc:
                # 加速阶段
                acc_array[i] = acceleration
                velocity[i] = acceleration * t
                position[i] = 0.5 * acceleration * t**2
            elif t <= t_acc + t_const:
                # 匀速阶段
                acc_array[i] = 0
                velocity[i] = actual_max_vel
                position[i] = d_acc + actual_max_vel * (t - t_acc)
            else:
                # 减速阶段
                t_dec = t - t_acc - t_const
                acc_array[i] = -acceleration
                velocity[i] = actual_max_vel - acceleration * t_dec
                position[i] = (d_acc + actual_max_vel * t_const + 
                              actual_max_vel * t_dec - 0.5 * acceleration * t_dec**2)
        
        return time, position, velocity, acc_array
    
    @staticmethod
    def generate_sinusoidal_trajectory(
        amplitude: float,
        frequency: float,
        num_cycles: float = 2.0,
        dt: float = 0.001
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        生成正弦轨迹
        
        参数:
            amplitude: 振幅
            frequency: 频率 (Hz)
            num_cycles: 周期数
            dt: 采样间隔 (秒)
            
        返回:
            (time, position, velocity, acceleration): 时间、位置、速度、加速度数组
        """
        period = 1.0 / frequency
        duration = num_cycles * period
        
        num_samples = int(np.ceil(duration / dt)) + 1
        time = np.arange(num_samples) * dt
        
        omega = 2 * np.pi * frequency
        
        position = amplitude * np.sin(omega * time)
        velocity = amplitude * omega * np.cos(omega * time)
        acceleration = -amplitude * omega**2 * np.sin(omega * time)
        
        return time, position, velocity, acceleration
    
    @staticmethod
    def generate_step_trajectory(
        step_amplitude: float,
        duration: float = 1.0,
        step_time: float = 0.1,
        dt: float = 0.001
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        生成阶跃轨迹
        
        参数:
            step_amplitude: 阶跃幅度
            duration: 总持续时间
            step_time: 阶跃发生时间
            dt: 采样间隔
            
        返回:
            (time, position): 时间和位置数组
        """
        num_samples = int(np.ceil(duration / dt)) + 1
        time = np.arange(num_samples) * dt
        
        position = np.zeros(num_samples)
        step_idx = int(step_time / dt)
        position[step_idx:] = step_amplitude
        
        return time, position
    
    @staticmethod
    def generate_s_curve_trajectory(
        distance: float,
        max_velocity: float,
        max_acceleration: float,
        max_jerk: float,
        dt: float = 0.001
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        生成S曲线轨迹（七段式）
        
        比梯形速度更平滑的运动曲线，限制加加速度（jerk）。
        
        参数:
            distance: 总行程
            max_velocity: 最大速度
            max_acceleration: 最大加速度
            max_jerk: 最大加加速度
            dt: 采样间隔
            
        返回:
            (time, position, velocity, acceleration, jerk): 五个数组
        """
        # 计算各阶段时间
        # 加加速阶段时间
        t_j = max_acceleration / max_jerk
        
        # 加速阶段时间（线性加速部分）
        v_at_end_of_jerk = 0.5 * max_jerk * t_j**2
        t_a = (max_velocity - 2 * v_at_end_of_jerk) / max_acceleration
        
        if t_a < 0:
            # 无法达到最大加速度，重新计算
            t_j = np.sqrt(max_velocity / (2 * max_jerk))
            t_a = 0
        
        # 简化实现：使用近似的S曲线
        # 这里使用多项式平滑
        t_total_acc = 2 * t_j + t_a
        d_acc = max_velocity * t_total_acc / 2
        
        if 2 * d_acc > distance:
            # 缩小速度
            scale = np.sqrt(distance / (2 * d_acc))
            max_velocity *= scale
            t_total_acc *= scale
            d_acc = distance / 2
        
        d_const = distance - 2 * d_acc
        t_const = d_const / max_velocity if max_velocity > 0 else 0
        
        t_total = 2 * t_total_acc + t_const
        
        num_samples = int(np.ceil(t_total / dt)) + 1
        time = np.arange(num_samples) * dt
        
        # 使用五次多项式生成平滑曲线
        position = np.zeros(num_samples)
        velocity = np.zeros(num_samples)
        acceleration = np.zeros(num_samples)
        jerk = np.zeros(num_samples)
        
        for i, t in enumerate(time):
            if t <= t_total_acc:
                # 加速阶段：使用五次多项式
                tau = t / t_total_acc
                # 五次多项式: s = 10*tau^3 - 15*tau^4 + 6*tau^5
                s = tau**3 * (10 - 15*tau + 6*tau**2)
                ds = (30*tau**2 - 60*tau**3 + 30*tau**4) / t_total_acc
                dds = (60*tau - 180*tau**2 + 120*tau**3) / t_total_acc**2
                ddds = (60 - 360*tau + 360*tau**2) / t_total_acc**3
                
                position[i] = d_acc * s
                velocity[i] = d_acc * ds
                acceleration[i] = d_acc * dds
                jerk[i] = d_acc * ddds
                
            elif t <= t_total_acc + t_const:
                # 匀速阶段
                position[i] = d_acc + max_velocity * (t - t_total_acc)
                velocity[i] = max_velocity
                acceleration[i] = 0
                jerk[i] = 0
                
            else:
                # 减速阶段
                t_dec = t - t_total_acc - t_const
                tau = 1 - t_dec / t_total_acc
                s = tau**3 * (10 - 15*tau + 6*tau**2)
                ds = (30*tau**2 - 60*tau**3 + 30*tau**4) / t_total_acc
                
                position[i] = distance - d_acc * s
                velocity[i] = d_acc * ds
                acceleration[i] = -d_acc * (60*tau - 180*tau**2 + 120*tau**3) / t_total_acc**2
                jerk[i] = d_acc * (60 - 360*tau + 360*tau**2) / t_total_acc**3
        
        return time, position, velocity, acceleration, jerk


def shape_trajectory(
    time: np.ndarray,
    trajectory: np.ndarray,
    natural_frequency: float,
    damping_ratio: float = 0.0,
    shaper_type: str = 'ZVD'
) -> Tuple[np.ndarray, np.ndarray]:
    """
    便捷函数：对轨迹进行整形
    
    参数:
        time: 时间数组
        trajectory: 轨迹数组
        natural_frequency: 固有频率 (Hz)
        damping_ratio: 阻尼比
        shaper_type: 整形器类型
        
    返回:
        (shaped_time, shaped_trajectory): 整形后的时间和轨迹
        
    示例:
        >>> t = np.linspace(0, 1, 1000)
        >>> pos = t * 100  # 线性运动
        >>> shaped_t, shaped_pos = shape_trajectory(t, pos, 30.0, 0.05, 'ZVD')
    """
    shaper = InputShaper(
        natural_frequency=natural_frequency,
        damping_ratio=damping_ratio,
        shaper_type=shaper_type
    )
    return shaper.shape_trajectory(time, trajectory)


def compare_shaping_methods(
    time: np.ndarray,
    trajectory: np.ndarray,
    natural_frequency: float,
    damping_ratio: float = 0.0,
    methods: List[str] = None
) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
    """
    比较不同整形方法的效果
    
    参数:
        time: 时间数组
        trajectory: 输入轨迹
        natural_frequency: 固有频率 (Hz)
        damping_ratio: 阻尼比
        methods: 要比较的方法列表，默认 ['ZV', 'ZVD', 'ZVDD']
        
    返回:
        {方法名: (整形后时间, 整形后轨迹)} 的字典
    """
    if methods is None:
        methods = ['ZV', 'ZVD', 'ZVDD']
    
    results = {}
    
    for method in methods:
        shaper = InputShaper(
            natural_frequency=natural_frequency,
            damping_ratio=damping_ratio,
            shaper_type=method
        )
        shaped_time, shaped_traj = shaper.shape_trajectory(time, trajectory)
        results[method] = (shaped_time, shaped_traj)
    
    return results
