"""
Input Shaping信号处理模块。

提供脉冲生成、轨迹卷积、系统脉冲响应计算等功能。

核心功能：
1. 将脉冲序列转换为离散时域信号
2. 实现脉冲与参考轨迹的卷积（模拟整形效果）
3. 计算二阶系统的脉冲响应
4. 轨迹和信号的时域分析
"""

import numpy as np
from typing import Tuple, List, Optional
import math
from scipy import signal as scipy_signal


def generate_impulse_train(times: List[float], 
                           amplitudes: List[float],
                           total_duration: float,
                           sampling_rate: float) -> np.ndarray:
    """
    根据脉冲时间和幅值生成脉冲序列。
    
    将理想的delta函数脉冲离散化为采样数组。
    
    参数:
        times (List[float]): 脉冲发生的时刻，单位秒
        amplitudes (List[float]): 对应脉冲的幅值
        total_duration (float): 总信号长度，单位秒
        sampling_rate (float): 采样率，单位Hz
    
    返回:
        np.ndarray: 形状为 (num_samples,) 的脉冲信号数组
    
    说明:
        在实际离散系统中，delta函数用单一采样点表示
        该函数在最近的采样时刻处放置幅值
    
    使用示例:
        >>> times = [0, 0.1]
        >>> amps = [0.6, 0.4]
        >>> signal = generate_impulse_train(times, amps, 0.2, 1000)
        >>> print(signal.shape)  # (200,)
    """
    if len(times) != len(amplitudes):
        raise ValueError("脉冲时间和幅值列表长度必须相同")
    
    if total_duration <= 0:
        raise ValueError("总时长必须大于0")
    
    if sampling_rate <= 0:
        raise ValueError("采样率必须大于0")
    
    # 生成时间向量
    num_samples = int(total_duration * sampling_rate)
    t = np.linspace(0, total_duration, num_samples, endpoint=False)
    
    # 初始化脉冲信号
    impulse_train = np.zeros(num_samples)
    
    # 在指定时刻放置脉冲
    for t_impulse, amplitude in zip(times, amplitudes):
        # 找到最近的采样点
        idx = np.argmin(np.abs(t - t_impulse))
        if idx < num_samples:
            impulse_train[idx] = amplitude
    
    return impulse_train


def get_system_impulse_response(natural_frequency: float,
                                damping_ratio: float,
                                duration: float,
                                sampling_rate: float) -> np.ndarray:
    """
    计算二阶系统的脉冲响应。
    
    对于欠阻尼系统 (ζ < 1)：
        h(t) = (ωn / ωd) * e^(-ζ*ωn*t) * sin(ωd*t)
    
    其中 ωd = ωn * sqrt(1 - ζ²) 为阻尼振动频率
    
    参数:
        natural_frequency (float): 系统自然频率，单位rad/s
        damping_ratio (float): 系统阻尼比，范围[0, 1]
        duration (float): 脉冲响应持续时间，单位秒
        sampling_rate (float): 采样率，单位Hz
    
    返回:
        np.ndarray: 形状为 (num_samples,) 的脉冲响应序列
    
    说明:
        脉冲响应描述系统对单位脉冲输入的响应
        用于模拟整形脉冲经过系统的效果
    
    使用示例:
        >>> h = get_system_impulse_response(10.0, 0.05, 1.0, 1000)
        >>> print(h.shape)  # (1000,)
    """
    if natural_frequency <= 0:
        raise ValueError("自然频率必须大于0")
    
    if not (0 <= damping_ratio <= 1):
        raise ValueError("阻尼比必须在[0, 1]范围内")
    
    # 生成时间向量
    num_samples = int(duration * sampling_rate)
    t = np.linspace(0, duration, num_samples, endpoint=False)
    
    # 计算阻尼振动频率
    omega_d = natural_frequency * np.sqrt(1 - damping_ratio ** 2)
    
    if omega_d == 0:  # 过阻尼或临界阻尼
        # 此时响应为指数衰减（不振荡）
        h = natural_frequency ** 2 * t * np.exp(-natural_frequency * t)
    else:
        # 欠阻尼情况：振荡响应
        decay = np.exp(-damping_ratio * natural_frequency * t)
        oscillation = np.sin(omega_d * t)
        h = (natural_frequency / omega_d) * decay * oscillation
    
    return h


def convolve_trajectory_with_shaper(reference_trajectory: np.ndarray,
                                     shaper_impulses: np.ndarray,
                                     mode: str = 'full') -> np.ndarray:
    """
    将参考轨迹与整形脉冲进行卷积。
    
    模拟参考轨迹经过整形后的效果。
    原理：y(t) = ∫ x(τ) * h(t-τ) dτ (连续卷积)
         y[n] = Σ x[k] * h[n-k] (离散卷积)
    
    参数:
        reference_trajectory (np.ndarray): 参考轨迹信号，形状 (N,)
        shaper_impulses (np.ndarray): 整形脉冲序列，形状 (M,)
        mode (str): 卷积模式
                   'full': 返回完整卷积结果，长度为 N+M-1
                   'same': 返回与参考轨迹等长的结果，长度为 N
                   'valid': 返回有效卷积部分，长度为 N-M+1
    
    返回:
        np.ndarray: 卷积结果（整形后的轨迹）
    
    说明:
        整形后的轨迹长度会增加（在'full'模式下）
        'same'模式常用于实际应用，只返回原始长度部分
    
    使用示例:
        >>> traj = np.ones(100)  # 参考轨迹
        >>> shaper = np.array([0.6, 0.4])  # 脉冲幅值
        >>> shaped_traj = convolve_trajectory_with_shaper(traj, shaper)
    """
    if mode not in ['full', 'same', 'valid']:
        raise ValueError("mode必须为'full'、'same'或'valid'")
    
    # 使用scipy的卷积，更高效
    result = scipy_signal.convolve(reference_trajectory, 
                                    shaper_impulses, 
                                    mode=mode)
    
    return result


def create_trapezoidal_trajectory(max_velocity: float,
                                   acceleration: float,
                                   distance: float,
                                   sampling_rate: float) -> Tuple[np.ndarray, float]:
    """
    生成梯形速度轨迹（加速-匀速-减速）。
    
    用于模拟3D打印机的典型运动指令。
    
    参数:
        max_velocity (float): 最大速度，单位mm/s或任意长度单位
        acceleration (float): 加速度，单位 (长度单位)/s²
        distance (float): 总位移距离
        sampling_rate (float): 采样率，单位Hz
    
    返回:
        Tuple[np.ndarray, float]: 
            - velocity_profile: 速度轨迹，形状 (N,)
            - total_duration: 总时长，单位秒
    
    说明:
        梯形轨迹包含三个阶段：
        1. 加速阶段：速度从0线性增加到max_velocity
        2. 匀速阶段：保持max_velocity
        3. 减速阶段：线性减速到0
        
        如果距离太短，可能没有匀速阶段
    
    使用示例:
        >>> v_profile, duration = create_trapezoidal_trajectory(
        ...     max_velocity=10.0,
        ...     acceleration=5.0,
        ...     distance=100.0,
        ...     sampling_rate=1000.0
        ... )
    """
    if max_velocity <= 0 or acceleration <= 0 or distance <= 0:
        raise ValueError("速度、加速度和距离都必须大于0")
    
    # 加速时间
    t_accel = max_velocity / acceleration
    # 加速距离
    s_accel = 0.5 * acceleration * t_accel ** 2
    
    # 减速时间和距离相同
    t_decel = t_accel
    s_decel = s_accel
    
    # 匀速距离
    s_const = distance - s_accel - s_decel
    
    if s_const < 0:
        # 距离太短，无法达到max_velocity
        # 调整为三角形轨迹
        t_peak = np.sqrt(distance / acceleration)
        actual_max_v = acceleration * t_peak
        total_duration = 2 * t_peak
    else:
        # 正常梯形轨迹
        t_const = s_const / max_velocity
        total_duration = t_accel + t_const + t_decel
    
    # 生成时间向量
    num_samples = int(total_duration * sampling_rate)
    t = np.linspace(0, total_duration, num_samples)
    
    # 构造速度轨迹
    velocity_profile = np.zeros_like(t)
    
    for i, time in enumerate(t):
        if time < t_accel:
            # 加速阶段
            velocity_profile[i] = acceleration * time
        elif time < t_accel + t_const:
            # 匀速阶段
            velocity_profile[i] = max_velocity
        else:
            # 减速阶段
            velocity_profile[i] = max_velocity - acceleration * (time - t_accel - t_const)
    
    # 确保速度非负
    velocity_profile = np.maximum(velocity_profile, 0)
    
    return velocity_profile, total_duration


def create_step_input(step_magnitude: float,
                     step_time: float,
                     total_duration: float,
                     sampling_rate: float) -> np.ndarray:
    """
    生成阶跃输入信号。
    
    在指定时刻产生一个阶跃变化（从0跳到step_magnitude）。
    
    参数:
        step_magnitude (float): 阶跃大小
        step_time (float): 阶跃发生的时刻，单位秒
        total_duration (float): 总时长，单位秒
        sampling_rate (float): 采样率，单位Hz
    
    返回:
        np.ndarray: 阶跃信号，形状 (N,)
    
    使用示例:
        >>> step_signal = create_step_input(1.0, 0.1, 1.0, 1000)
    """
    num_samples = int(total_duration * sampling_rate)
    t = np.linspace(0, total_duration, num_samples, endpoint=False)
    
    step_signal = np.where(t >= step_time, step_magnitude, 0)
    
    return step_signal


def calculate_trajectory_difference(original: np.ndarray,
                                     shaped: np.ndarray) -> Tuple[float, float, np.ndarray]:
    """
    计算原始轨迹和整形轨迹的差异。
    
    参数:
        original (np.ndarray): 原始轨迹
        shaped (np.ndarray): 整形后的轨迹
    
    返回:
        Tuple[float, float, np.ndarray]:
            - mse: 均方误差 (Mean Squared Error)
            - mae: 平均绝对误差 (Mean Absolute Error)
            - difference: 差异信号
    
    说明:
        如果两个轨迹长度不同，自动截断较长的部分
    """
    # 确保长度相同
    min_len = min(len(original), len(shaped))
    orig = original[:min_len]
    shap = shaped[:min_len]
    
    # 计算差异
    difference = shap - orig
    
    # 均方误差
    mse = np.mean(difference ** 2)
    
    # 平均绝对误差
    mae = np.mean(np.abs(difference))
    
    return mse, mae, difference


def downsample_signal(signal: np.ndarray, factor: int) -> np.ndarray:
    """
    对信号进行下采样。
    
    参数:
        signal (np.ndarray): 原始信号
        factor (int): 下采样因子（每隔factor个样本取一个）
    
    返回:
        np.ndarray: 下采样后的信号
    
    说明:
        用于降低数据量，便于可视化和分析
    """
    if factor <= 0:
        raise ValueError("下采样因子必须大于0")
    
    return signal[::factor]


def upsample_signal(signal: np.ndarray, factor: int) -> np.ndarray:
    """
    对信号进行上采样（零插值）。
    
    在原始样本之间插入0。
    
    参数:
        signal (np.ndarray): 原始信号
        factor (int): 上采样因子
    
    返回:
        np.ndarray: 上采样后的信号
    
    说明:
        用于提高时间分辨率
        需要配合滤波器使用才能得到平滑的插值
    """
    if factor <= 1:
        raise ValueError("上采样因子必须大于1")
    
    output_len = len(signal) * factor
    upsampled = np.zeros(output_len)
    upsampled[::factor] = signal
    
    return upsampled


def apply_filter(signal: np.ndarray,
                 filter_type: str = 'lowpass',
                 cutoff_frequency: float = 10.0,
                 sampling_rate: float = 1000.0,
                 order: int = 4) -> np.ndarray:
    """
    应用数字滤波器到信号。
    
    参数:
        signal (np.ndarray): 输入信号
        filter_type (str): 滤波器类型
                          'lowpass': 低通滤波器
                          'highpass': 高通滤波器
                          'bandpass': 带通滤波器
        cutoff_frequency (float): 截止频率，单位Hz
        sampling_rate (float): 采样率，单位Hz
        order (int): 滤波器阶数
    
    返回:
        np.ndarray: 滤波后的信号
    
    说明:
        使用Butterworth滤波器
    """
    # 归一化截止频率
    nyquist = sampling_rate / 2
    normalized_cutoff = cutoff_frequency / nyquist
    
    if normalized_cutoff <= 0 or normalized_cutoff >= 1:
        raise ValueError(f"截止频率必须在(0, {nyquist})范围内")
    
    # 设计滤波器
    b, a = scipy_signal.butter(order, normalized_cutoff, 
                                btype=filter_type)
    
    # 应用滤波器
    filtered_signal = scipy_signal.filtfilt(b, a, signal)
    
    return filtered_signal
