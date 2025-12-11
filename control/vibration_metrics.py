"""
振动性能评估模块。

提供用于量化整形效果的各种指标：
- 残余振动幅值
- 超调量
- 稳定时间
- 鲁棒性评估

这些指标用于评估整形算法的性能。
"""

import numpy as np
from typing import Dict, Tuple, List
from scipy.fft import fft, fftfreq


def residual_vibration(signal: np.ndarray, dt: float = 1.0) -> float:
    """
    计算残余振动幅值（Residual Vibration Amplitude）。
    
    定义：最后一个完整周期内的振幅（峰值与谷值的差）。
    
    参数:
        signal (np.ndarray): 响应信号
        dt (float): 时间步长，单位秒。
                   在计算周期时使用，default=1.0（无需时间缩放）
    
    返回:
        float: 残余振动幅值
    
    说明:
        用于定量评估整形效果
        幅值越小，整形效果越好
    
    使用示例:
        >>> signal = np.sin(np.linspace(0, 10*np.pi, 1000))
        >>> rv = residual_vibration(signal)
    """
    if len(signal) < 10:
        return np.max(np.abs(signal))
    
    # 使用最后1/4的信号来估计残余振动
    last_quarter = signal[int(-len(signal)/4):]
    
    peak_value = np.max(last_quarter)
    trough_value = np.min(last_quarter)
    
    amplitude = peak_value - trough_value
    
    return amplitude


def residual_vibration_rms(signal: np.ndarray, 
                           sampling_rate: float = 1000.0,
                           window_duration: float = 0.1) -> float:
    """
    计算残余振动的RMS（均方根）值。
    
    参数:
        signal (np.ndarray): 响应信号
        sampling_rate (float): 采样率，单位Hz
        window_duration (float): 计算RMS的时间窗口，单位秒
    
    返回:
        float: 残余振动RMS值
    
    说明:
        RMS值对高频噪声更敏感
        通常用于更严格的振动评估
    """
    # 计算窗口大小
    window_samples = int(window_duration * sampling_rate)
    
    if window_samples > len(signal):
        window_samples = len(signal)
    
    # 使用最后的samples计算RMS
    last_signal = signal[-window_samples:]
    
    rms_value = np.sqrt(np.mean(last_signal ** 2))
    
    return rms_value


def peak_overshoot(signal: np.ndarray) -> float:
    """
    计算最大超调量。
    
    定义：(peak - final_value) / |final_value| * 100%
    
    参数:
        signal (np.ndarray): 响应信号（通常是阶跃响应）
    
    返回:
        float: 超调百分比（0-100）
    
    说明:
        用于评估系统的稳定性
        超调越小，系统阻尼越好
    """
    if len(signal) < 100:
        return 0.0
    
    final_value = np.mean(signal[-100:])
    
    if final_value == 0:
        return 0.0
    
    peak_value = np.max(signal)
    
    overshoot = (peak_value - final_value) / np.abs(final_value) * 100
    
    return max(0, overshoot)


def settling_time(signal: np.ndarray, 
                 dt: float = 1.0,
                 threshold: float = 0.02) -> float:
    """
    计算稳定时间（Settling Time）。
    
    定义：信号偏离最终值不超过threshold倍的时刻。
    
    参数:
        signal (np.ndarray): 响应信号
        dt (float): 时间步长
        threshold (float): 稳定带阈值（相对于最终值）
    
    返回:
        float: 稳定时间，单位秒。如果未稳定返回None
    
    说明:
        threshold=0.02 表示±2%的稳定带
        threshold=0.05 表示±5%的稳定带
    
    使用示例:
        >>> st = settling_time(signal, dt=0.001, threshold=0.02)
    """
    if len(signal) < 100:
        return None
    
    final_value = np.mean(signal[-100:])
    
    # 如果最终值为0，无法定义相对稳定带
    if np.abs(final_value) < 1e-10:
        threshold_abs = threshold
    else:
        threshold_abs = threshold * np.abs(final_value)
    
    # 从后向前查找，找到第一个进入稳定带的时刻
    for i in range(len(signal) - 1, -1, -1):
        if np.abs(signal[i] - final_value) > threshold_abs:
            # 返回离开稳定带的时刻
            return (i + 1) * dt
    
    return 0.0  # 全程在稳定带内


def frequency_spectrum(signal: np.ndarray,
                      sampling_rate: float = 1000.0) -> Tuple[np.ndarray, np.ndarray]:
    """
    计算信号的频谱（使用FFT）。
    
    参数:
        signal (np.ndarray): 输入信号
        sampling_rate (float): 采样率，单位Hz
    
    返回:
        Tuple[np.ndarray, np.ndarray]:
            - frequencies: 频率数组，单位Hz
            - magnitude: 幅值谱（单边谱）
    
    说明:
        返回的是单边谱，幅值已归一化
    
    使用示例:
        >>> freqs, mag = frequency_spectrum(signal, 1000)
    """
    n = len(signal)
    
    # 计算FFT
    fft_result = fft(signal)
    
    # 计算幅值（取模）
    magnitude = np.abs(fft_result) / n
    
    # 取单边谱（只要前一半）
    magnitude = magnitude[:n//2]
    magnitude[1:-1] *= 2  # 除DC和Nyquist外的频率分量乘以2
    
    # 计算对应的频率
    frequencies = fftfreq(n, 1/sampling_rate)[:n//2]
    
    return frequencies, magnitude


def dominant_frequency(signal: np.ndarray,
                      sampling_rate: float = 1000.0) -> Tuple[float, float]:
    """
    找到信号的主导频率。
    
    参数:
        signal (np.ndarray): 输入信号
        sampling_rate (float): 采样率
    
    返回:
        Tuple[float, float]:
            - frequency: 主导频率，单位Hz
            - magnitude: 该频率的幅值
    """
    freqs, mag = frequency_spectrum(signal, sampling_rate)
    
    # 忽略DC分量
    idx = np.argmax(mag[1:]) + 1
    
    return freqs[idx], mag[idx]


def vibration_reduction_ratio(original_signal: np.ndarray,
                             shaped_signal: np.ndarray) -> float:
    """
    计算振动抑制比（Vibration Reduction Ratio）。
    
    定义：1 - (shaped_amplitude / original_amplitude) * 100%
    
    参数:
        original_signal (np.ndarray): 未整形时的响应
        shaped_signal (np.ndarray): 整形后的响应
    
    返回:
        float: 振动抑制比（0-100%）
        
    说明:
        比值越大，整形效果越好
    
    使用示例:
        >>> reduction = vibration_reduction_ratio(response1, response2)
    """
    # 确保长度相同
    min_len = min(len(original_signal), len(shaped_signal))
    orig = original_signal[:min_len]
    shap = shaped_signal[:min_len]
    
    # 计算各自的残余振动
    original_rv = residual_vibration(orig)
    shaped_rv = residual_vibration(shap)
    
    if original_rv == 0:
        return 0.0
    
    reduction = (1 - shaped_rv / original_rv) * 100
    
    return max(0, reduction)  # 确保非负


def robustness_to_frequency_error(shaper,
                                  system,
                                  input_signal: np.ndarray,
                                  dt: float,
                                  frequency_error_range: Tuple[float, float] = (-0.3, 0.3),
                                  num_points: int = 21) -> Dict:
    """
    评估整形器对频率误差的鲁棒性。
    
    参数:
        shaper: InputShaper对象，包含脉冲序列
        system: VibrationSystem对象，代表实际系统
        input_signal (np.ndarray): 输入信号
        dt (float): 时间步长
        frequency_error_range (Tuple[float, float]): 频率误差范围
                                                     例如(-0.3, 0.3)表示±30%
        num_points (int): 扫描点数
    
    返回:
        Dict: 包含以下键值对
            - 'frequency_errors': 频率误差列表
            - 'residual_vibrations': 对应的残余振动
            - 'reduction_ratios': 对应的振动抑制比
    
    说明:
        频率误差越大，整形器性能衰退得越快
        这反映了算法对模型参数不确定性的容错能力
    """
    from control.input_shaping import InputShaper
    from control.vibration_simulator import VibrationSystem
    from control.signal_processing import (
        generate_impulse_train, convolve_trajectory_with_shaper
    )
    
    # 原始系统的参数
    nominal_freq = system.omega_n
    damping = system.zeta
    
    # 生成频率误差序列
    errors = np.linspace(frequency_error_range[0], 
                        frequency_error_range[1], 
                        num_points)
    
    residual_vibrations = []
    reduction_ratios = []
    
    # 获取整形脉冲序列（假设使用标称频率计算）
    times, amps = shaper.get_impulse_sequence('zvd')
    
    # 未整形的响应
    response_unshape = system.simulate(input_signal, dt)
    unshape_rv = residual_vibration(response_unshape['acceleration'])
    
    for error in errors:
        # 实际系统频率（误差后）
        actual_freq = nominal_freq * (1 + error)
        
        # 创建实际系统
        actual_system = VibrationSystem(actual_freq, damping)
        
        # 生成整形信号
        sampling_rate = 1.0 / dt
        shaper_signal = generate_impulse_train(
            times, amps, times[-1], sampling_rate
        )
        
        # 整形输入信号
        shaped_input = convolve_trajectory_with_shaper(
            input_signal, shaper_signal, mode='same'
        )
        
        # 仿真
        response_shape = actual_system.simulate(shaped_input, dt)
        
        # 计算残余振动
        rv = residual_vibration(response_shape['acceleration'])
        residual_vibrations.append(rv)
        
        # 计算振动抑制比
        reduction = (1 - rv / unshape_rv) * 100 if unshape_rv > 0 else 0
        reduction_ratios.append(max(0, reduction))
    
    return {
        'frequency_errors': (errors * 100).tolist(),  # 转换为百分比
        'residual_vibrations': residual_vibrations,
        'reduction_ratios': reduction_ratios,
    }


def compare_algorithms(shapers: Dict,
                      system,
                      input_signal: np.ndarray,
                      dt: float) -> Dict:
    """
    对比不同整形算法的性能。
    
    参数:
        shapers (Dict): 多个整形器，键为算法名，值为(times, amps)元组
        system: VibrationSystem对象
        input_signal (np.ndarray): 输入信号
        dt (float): 时间步长
    
    返回:
        Dict: 性能对比结果
    
    使用示例:
        >>> from control.input_shaping import InputShaper
        >>> shaper = InputShaper(10.0, 0.05)
        >>> shapers = {
        ...     'ZV': shaper.zv_shaping(),
        ...     'ZVD': shaper.zvd_shaping(),
        ...     'ZVDD': shaper.zvdd_shaping(),
        ... }
        >>> comparison = compare_algorithms(shapers, system, signal, 0.001)
    """
    from control.signal_processing import (
        generate_impulse_train, convolve_trajectory_with_shaper
    )
    
    results = {}
    sampling_rate = 1.0 / dt
    
    for algo_name, (times, amps) in shapers.items():
        # 生成整形脉冲
        shaper_signal = generate_impulse_train(
            times, amps, times[-1], sampling_rate
        )
        
        # 整形输入
        shaped_input = convolve_trajectory_with_shaper(
            input_signal, shaper_signal, mode='same'
        )
        
        # 仿真
        response = system.simulate(shaped_input, dt)
        
        # 计算指标
        rv = residual_vibration(response['acceleration'])
        st = settling_time(response['position'], dt=dt)
        os = peak_overshoot(response['position'])
        shaping_duration = times[-1]
        
        results[algo_name] = {
            'residual_vibration': rv,
            'settling_time': st,
            'overshoot': os,
            'shaping_duration': shaping_duration,
            'num_impulses': len(times),
        }
    
    return results


def print_metrics_table(metrics: Dict):
    """
    打印性能指标对比表。
    
    参数:
        metrics (Dict): compare_algorithms() 返回的结果
    
    说明:
        用于打印易读的文本表格
    """
    print("\n" + "="*80)
    print("算法性能对比表")
    print("="*80)
    print(f"{'算法':<15} {'残余振动':<15} {'稳定时间(s)':<15} "
          f"{'超调(%)':<15} {'整形时间(s)':<15} {'脉冲数':<10}")
    print("-"*80)
    
    for algo_name, metrics_data in metrics.items():
        rv = metrics_data['residual_vibration']
        st = metrics_data['settling_time']
        os = metrics_data['overshoot']
        duration = metrics_data['shaping_duration']
        num_pulses = metrics_data['num_impulses']
        
        st_str = f"{st:.4f}" if st is not None else "N/A"
        
        print(f"{algo_name:<15} {rv:<15.6f} {st_str:<15} "
              f"{os:<15.2f} {duration:<15.6f} {num_pulses:<10}")
    
    print("="*80 + "\n")
