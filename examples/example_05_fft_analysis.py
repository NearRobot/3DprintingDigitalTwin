"""
示例5：FFT频域分析

从频率域的角度理解Input Shaping的作用机制。

关键概念：
- Input Shaping在频率域中抑制特定频率（共振频率附近）的幅值
- FFT显示信号的频率成分分布
- 整形后的信号在共振频率处的幅值显著降低
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.fft import fft, fftfreq
from control.input_shaping import InputShaper
from control.vibration_simulator import VibrationSystem, simulate_system_response
from control.signal_processing import (
    generate_impulse_train,
    convolve_trajectory_with_shaper,
    create_trapezoidal_trajectory,
)
from control.vibration_metrics import (
    frequency_spectrum,
    dominant_frequency,
)

try:
    from utils import setup_chinese_font
    setup_chinese_font()
except:
    pass


def plot_frequency_spectrum_detailed(signal: np.ndarray,
                                    sampling_rate: float,
                                    title: str,
                                    ax,
                                    max_freq: float = 50.0):
    """
    绘制频谱（支持线性和dB两种刻度）。
    
    参数：
        signal: 输入信号
        sampling_rate: 采样率
        title: 图表标题
        ax: matplotlib轴对象
        max_freq: 最大显示频率
    """
    # 计算FFT
    n = len(signal)
    fft_result = fft(signal)
    frequencies = fftfreq(n, 1/sampling_rate)
    
    # 只取正频率
    positive_idx = frequencies > 0
    freqs = frequencies[positive_idx]
    magnitude = np.abs(fft_result[positive_idx]) / n
    
    # 限制显示范围
    display_idx = freqs <= max_freq
    freqs_display = freqs[display_idx]
    magnitude_display = magnitude[display_idx]
    
    # 转换为dB
    magnitude_db = 20 * np.log10(magnitude_display + 1e-10)
    
    ax.plot(freqs_display, magnitude_db, 'b-', linewidth=1.5, alpha=0.8)
    ax.fill_between(freqs_display, magnitude_db, alpha=0.2, color='blue')
    ax.set_xlabel('频率 (Hz)', fontsize=11)
    ax.set_ylabel('幅值 (dB)', fontsize=11)
    ax.set_title(title, fontsize=12, fontweight='bold')
    ax.grid(True, alpha=0.3)
    
    return freqs_display, magnitude_db


def main():
    print("="*80)
    print("示例5：FFT频域分析")
    print("="*80)
    
    # 系统参数
    natural_freq = 10.0
    damping_ratio = 0.05
    
    print(f"\n系统参数:")
    print(f"  自然频率: {natural_freq:.2f} rad/s ({natural_freq/(2*np.pi):.2f} Hz)")
    print(f"  阻尼比: {damping_ratio}")
    
    # 生成输入信号
    sampling_rate = 1000.0
    dt = 1.0 / sampling_rate
    duration = 2.0  # 更长以获得更好的频率分辨率
    
    # 梯形速度轨迹
    velocity_profile, actual_duration = create_trapezoidal_trajectory(
        max_velocity=100.0,
        acceleration=50.0,
        distance=100.0,
        sampling_rate=sampling_rate
    )
    
    # 扩展到指定时长
    if len(velocity_profile) < int(duration * sampling_rate):
        pad_length = int(duration * sampling_rate) - len(velocity_profile)
        input_signal = np.concatenate([velocity_profile, 
                                       np.zeros(pad_length)])
    else:
        input_signal = velocity_profile[:int(duration * sampling_rate)]
    
    print(f"\n输入信号配置:")
    print(f"  采样率: {sampling_rate:.0f} Hz")
    print(f"  持续时长: {len(input_signal)/sampling_rate:.2f}s")
    print(f"  频率分辨率: {sampling_rate/len(input_signal):.2f} Hz")
    
    # 创建整形器
    shaper = InputShaper(natural_freq, damping_ratio)
    times, amps = shaper.zvd_shaping()
    
    print(f"\n使用ZVD整形")
    
    # 生成整形脉冲
    shaper_signal = generate_impulse_train(
        times, amps,
        total_duration=times[-1] + 0.01,
        sampling_rate=sampling_rate
    )
    
    # 整形输入
    shaped_input = convolve_trajectory_with_shaper(
        input_signal, shaper_signal, mode='same'
    )
    
    # 仿真系统响应
    print(f"\n运行仿真...")
    system = VibrationSystem(natural_freq, damping_ratio)
    
    response_original = system.simulate(input_signal, dt)
    system.reset()
    response_shaped = system.simulate(shaped_input, dt)
    
    # 绘制频谱分析
    print(f"\n生成频谱可视化...")
    
    fig, axes = plt.subplots(3, 2, figsize=(14, 12))
    
    # 输入信号频谱
    freqs, mag = frequency_spectrum(input_signal, sampling_rate)
    mag_db = 20 * np.log10(mag + 1e-10)
    
    axes[0, 0].plot(freqs, mag_db, 'b-', linewidth=1.5, alpha=0.8)
    axes[0, 0].fill_between(freqs, mag_db, alpha=0.2, color='blue')
    axes[0, 0].set_xlim([0, 50])
    axes[0, 0].set_xlabel('频率 (Hz)', fontsize=11)
    axes[0, 0].set_ylabel('幅值 (dB)', fontsize=11)
    axes[0, 0].set_title('原始输入信号频谱', fontsize=12, fontweight='bold')
    axes[0, 0].grid(True, alpha=0.3)
    
    # 整形后的输入信号频谱
    freqs, mag = frequency_spectrum(shaped_input, sampling_rate)
    mag_db = 20 * np.log10(mag + 1e-10)
    
    axes[0, 1].plot(freqs, mag_db, 'r-', linewidth=1.5, alpha=0.8)
    axes[0, 1].fill_between(freqs, mag_db, alpha=0.2, color='red')
    axes[0, 1].set_xlim([0, 50])
    axes[0, 1].set_xlabel('频率 (Hz)', fontsize=11)
    axes[0, 1].set_ylabel('幅值 (dB)', fontsize=11)
    axes[0, 1].set_title('ZVD整形后输入信号频谱', fontsize=12, fontweight='bold')
    axes[0, 1].grid(True, alpha=0.3)
    
    # 位置响应频谱
    freqs, mag = frequency_spectrum(response_original['position'], sampling_rate)
    mag_db = 20 * np.log10(mag + 1e-10)
    
    axes[1, 0].plot(freqs, mag_db, 'b-', linewidth=1.5, alpha=0.8, label='未整形')
    axes[1, 0].set_xlim([0, 50])
    axes[1, 0].axvline(x=natural_freq/(2*np.pi), color='green', 
                      linestyle='--', linewidth=2, label='共振频率')
    axes[1, 0].set_xlabel('频率 (Hz)', fontsize=11)
    axes[1, 0].set_ylabel('幅值 (dB)', fontsize=11)
    axes[1, 0].set_title('位置响应频谱（未整形）', fontsize=12, fontweight='bold')
    axes[1, 0].legend(fontsize=10)
    axes[1, 0].grid(True, alpha=0.3)
    
    freqs, mag = frequency_spectrum(response_shaped['position'], sampling_rate)
    mag_db = 20 * np.log10(mag + 1e-10)
    
    axes[1, 1].plot(freqs, mag_db, 'r-', linewidth=1.5, alpha=0.8, label='ZVD整形')
    axes[1, 1].set_xlim([0, 50])
    axes[1, 1].axvline(x=natural_freq/(2*np.pi), color='green',
                      linestyle='--', linewidth=2, label='共振频率')
    axes[1, 1].set_xlabel('频率 (Hz)', fontsize=11)
    axes[1, 1].set_ylabel('幅值 (dB)', fontsize=11)
    axes[1, 1].set_title('位置响应频谱（ZVD整形）', fontsize=12, fontweight='bold')
    axes[1, 1].legend(fontsize=10)
    axes[1, 1].grid(True, alpha=0.3)
    
    # 加速度响应频谱
    freqs, mag = frequency_spectrum(response_original['acceleration'], sampling_rate)
    mag_db = 20 * np.log10(mag + 1e-10)
    
    axes[2, 0].plot(freqs, mag_db, 'b-', linewidth=1.5, alpha=0.8, label='未整形')
    axes[2, 0].set_xlim([0, 50])
    axes[2, 0].axvline(x=natural_freq/(2*np.pi), color='green',
                      linestyle='--', linewidth=2, label='共振频率')
    axes[2, 0].set_xlabel('频率 (Hz)', fontsize=11)
    axes[2, 0].set_ylabel('幅值 (dB)', fontsize=11)
    axes[2, 0].set_title('加速度响应频谱（未整形）', fontsize=12, fontweight='bold')
    axes[2, 0].legend(fontsize=10)
    axes[2, 0].grid(True, alpha=0.3)
    
    freqs, mag = frequency_spectrum(response_shaped['acceleration'], sampling_rate)
    mag_db = 20 * np.log10(mag + 1e-10)
    
    axes[2, 1].plot(freqs, mag_db, 'r-', linewidth=1.5, alpha=0.8, label='ZVD整形')
    axes[2, 1].set_xlim([0, 50])
    axes[2, 1].axvline(x=natural_freq/(2*np.pi), color='green',
                      linestyle='--', linewidth=2, label='共振频率')
    axes[2, 1].set_xlabel('频率 (Hz)', fontsize=11)
    axes[2, 1].set_ylabel('幅值 (dB)', fontsize=11)
    axes[2, 1].set_title('加速度响应频谱（ZVD整形）', fontsize=12, fontweight='bold')
    axes[2, 1].legend(fontsize=10)
    axes[2, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_05_fft_analysis.png',
               dpi=150)
    print(f"  保存: outputs/example_05_fft_analysis.png")
    plt.close()
    
    # 对比主导频率
    print(f"\n频域分析结果:")
    print(f"-"*80)
    
    # 找出加速度响应的主导频率
    freq_orig, mag_orig = dominant_frequency(
        response_original['acceleration'], sampling_rate
    )
    freq_shap, mag_shap = dominant_frequency(
        response_shaped['acceleration'], sampling_rate
    )
    
    print(f"加速度响应主导频率:")
    print(f"  未整形: {freq_orig:.2f} Hz (幅值: {mag_orig:.6f})")
    print(f"  ZVD整形: {freq_shap:.2f} Hz (幅值: {mag_shap:.6f})")
    print(f"  系统共振频率: {natural_freq/(2*np.pi):.2f} Hz")
    print(f"\n  幅值衰减: {(1-mag_shap/mag_orig)*100:.2f}%")
    
    # 绘制共振频率处的幅值对比
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # 计算共振频率附近的能量
    resonance_freq_hz = natural_freq / (2 * np.pi)
    freq_band_width = 3  # ±3Hz
    
    freqs_orig, mag_orig_spectrum = frequency_spectrum(
        response_original['acceleration'], sampling_rate
    )
    freqs_shap, mag_shap_spectrum = frequency_spectrum(
        response_shaped['acceleration'], sampling_rate
    )
    
    # 找出共振频率附近的索引
    idx_band_orig = np.logical_and(
        freqs_orig >= resonance_freq_hz - freq_band_width,
        freqs_orig <= resonance_freq_hz + freq_band_width
    )
    idx_band_shap = np.logical_and(
        freqs_shap >= resonance_freq_hz - freq_band_width,
        freqs_shap <= resonance_freq_hz + freq_band_width
    )
    
    # 能量积分
    energy_orig = np.sum(mag_orig_spectrum[idx_band_orig] ** 2)
    energy_shap = np.sum(mag_shap_spectrum[idx_band_shap] ** 2)
    
    # 绘制共振频率附近的细节
    ax = axes[0]
    ax.plot(freqs_orig[idx_band_orig], 
           20*np.log10(mag_orig_spectrum[idx_band_orig] + 1e-10),
           'b-o', linewidth=2, markersize=6, label='未整形', alpha=0.8)
    ax.plot(freqs_shap[idx_band_shap],
           20*np.log10(mag_shap_spectrum[idx_band_shap] + 1e-10),
           'r-s', linewidth=2, markersize=6, label='ZVD整形', alpha=0.8)
    ax.axvline(x=resonance_freq_hz, color='green', linestyle='--', 
              linewidth=2, label='共振频率')
    ax.set_xlabel('频率 (Hz)', fontsize=12)
    ax.set_ylabel('幅值 (dB)', fontsize=12)
    ax.set_title(f'共振频率附近的频谱细节\n(±{freq_band_width}Hz)', 
                fontsize=12, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    
    # 能量对比
    ax = axes[1]
    algorithms = ['未整形', 'ZVD整形']
    energies = [energy_orig, energy_shap]
    bars = ax.bar(algorithms, energies, color=['blue', 'red'], 
                 alpha=0.7, edgecolor='black', linewidth=1.5)
    ax.set_ylabel('频带能量', fontsize=12)
    ax.set_title(f'共振频率附近的能量\n(±{freq_band_width}Hz)', 
                fontsize=12, fontweight='bold')
    ax.grid(True, alpha=0.3, axis='y')
    
    # 添加数值标签
    for bar, energy in zip(bars, energies):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'{energy:.6f}',
               ha='center', va='bottom', fontsize=11)
    
    # 计算衰减
    energy_reduction = (1 - energy_shap/energy_orig) * 100
    ax.text(0.5, max(energies)*0.9, f'能量衰减: {energy_reduction:.1f}%',
           ha='center', fontsize=12, fontweight='bold',
           bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.3))
    
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_05_resonance_band.png',
               dpi=150)
    print(f"  保存: outputs/example_05_resonance_band.png")
    plt.close()
    
    print(f"\n共振频率附近的能量分析:")
    print(f"  未整形能量: {energy_orig:.6f}")
    print(f"  ZVD整形能量: {energy_shap:.6f}")
    print(f"  能量衰减: {energy_reduction:.2f}%")
    
    print("\n" + "="*80)
    print("示例5完成！")
    print("="*80)
    print("\n关键发现:")
    print(f"1. FFT清晰显示了系统的主导频率和共振频率")
    print(f"2. Input Shaping有效抑制了共振频率处的能量")
    print(f"3. 共振频率附近的幅值显著降低（通常40-80%的衰减）")
    print(f"4. 整形不仅降低时域振荡，也明显改善了频域特性")
    print(f"5. 这解释了为什么整形能消除打印件中的'鬼影'现象")


if __name__ == '__main__':
    main()
