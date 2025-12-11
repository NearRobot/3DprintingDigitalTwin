"""
Input Shaping可视化模块。

提供各种图表用于展示脉冲序列、系统响应、性能指标等。
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib
from typing import Dict, List, Tuple, Optional

# 设置中文字体支持
try:
    from utils import setup_chinese_font
    setup_chinese_font()
except:
    # 如果无法导入中文字体设置，使用默认配置
    matplotlib.rcParams['font.sans-serif'] = ['DejaVu Sans']
    matplotlib.rcParams['axes.unicode_minus'] = False


def plot_impulse_sequences(shapers: Dict[str, Tuple],
                          figsize: Tuple = (12, 6),
                          save_path: Optional[str] = None):
    """
    绘制多个整形算法的脉冲序列对比图。
    
    参数:
        shapers (Dict[str, Tuple]): 多个整形器
                                   键为算法名，值为(times, amps)元组
        figsize (Tuple): 图表大小
        save_path (Optional[str]): 保存路径，不为None时保存图表
    
    使用示例:
        >>> from control.input_shaping import InputShaper
        >>> shaper = InputShaper(10.0, 0.05)
        >>> shapers = {
        ...     'ZV': shaper.zv_shaping(),
        ...     'ZVD': shaper.zvd_shaping(),
        ...     'ZVDD': shaper.zvdd_shaping(),
        ... }
        >>> plot_impulse_sequences(shapers)
    """
    num_shapers = len(shapers)
    fig, axes = plt.subplots(1, num_shapers, figsize=figsize)
    
    if num_shapers == 1:
        axes = [axes]
    
    for ax, (algo_name, (times, amps)) in zip(axes, shapers.items()):
        # 绘制脉冲柱状图
        ax.bar(range(len(times)), amps, width=0.6, alpha=0.7, 
               color='steelblue', edgecolor='black', linewidth=1.5)
        
        # 设置x轴为时间值
        ax.set_xticks(range(len(times)))
        ax.set_xticklabels([f"{t:.4f}" for t in times], rotation=45)
        
        ax.set_xlabel('脉冲时间 (秒)', fontsize=11)
        ax.set_ylabel('脉冲幅值', fontsize=11)
        ax.set_title(f'{algo_name} 脉冲序列\n'
                    f'脉冲数: {len(times)}, 整形时间: {times[-1]:.4f}s',
                    fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')
        ax.set_ylim([0, max(amps) * 1.2])
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    plt.show()


def plot_system_response_comparison(response_original: Dict,
                                    response_shaped: Dict,
                                    dt: float = 0.001,
                                    figsize: Tuple = (14, 10),
                                    save_path: Optional[str] = None):
    """
    绘制有无整形时的系统响应对比。
    
    参数:
        response_original (Dict): 原始响应，包含'position'、'velocity'、'acceleration'
        response_shaped (Dict): 整形后的响应
        dt (float): 时间步长
        figsize (Tuple): 图表大小
        save_path (Optional[str]): 保存路径
    
    使用示例:
        >>> from control.vibration_simulator import compare_with_without_shaping
        >>> comparison = compare_with_without_shaping(
        ...     original, shaped, 10.0, 0.05, 0.001
        ... )
        >>> plot_system_response_comparison(
        ...     comparison['original'],
        ...     comparison['shaped']
        ... )
    """
    time_orig = response_original['time']
    time_shaped = response_shaped['time']
    
    # 确保时间长度相同
    min_len = min(len(time_orig), len(time_shaped))
    
    fig, axes = plt.subplots(3, 1, figsize=figsize)
    
    # 位置响应
    axes[0].plot(time_orig[:min_len], response_original['position'][:min_len],
                'b-', label='未整形', linewidth=1.5, alpha=0.8)
    axes[0].plot(time_shaped[:min_len], response_shaped['position'][:min_len],
                'r--', label='整形后', linewidth=1.5, alpha=0.8)
    axes[0].set_ylabel('位置 (mm)', fontsize=11)
    axes[0].set_title('位置响应对比', fontsize=12, fontweight='bold')
    axes[0].legend(fontsize=10)
    axes[0].grid(True, alpha=0.3)
    
    # 速度响应
    axes[1].plot(time_orig[:min_len], response_original['velocity'][:min_len],
                'b-', label='未整形', linewidth=1.5, alpha=0.8)
    axes[1].plot(time_shaped[:min_len], response_shaped['velocity'][:min_len],
                'r--', label='整形后', linewidth=1.5, alpha=0.8)
    axes[1].set_ylabel('速度 (mm/s)', fontsize=11)
    axes[1].set_title('速度响应对比', fontsize=12, fontweight='bold')
    axes[1].legend(fontsize=10)
    axes[1].grid(True, alpha=0.3)
    
    # 加速度响应（振动最明显）
    axes[2].plot(time_orig[:min_len], response_original['acceleration'][:min_len],
                'b-', label='未整形', linewidth=1, alpha=0.8)
    axes[2].plot(time_shaped[:min_len], response_shaped['acceleration'][:min_len],
                'r--', label='整形后', linewidth=1, alpha=0.8)
    axes[2].set_xlabel('时间 (秒)', fontsize=11)
    axes[2].set_ylabel('加速度 (mm/s²)', fontsize=11)
    axes[2].set_title('加速度响应对比（振动最明显）', fontsize=12, fontweight='bold')
    axes[2].legend(fontsize=10)
    axes[2].grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    plt.show()


def plot_frequency_spectrum_comparison(signal_original: np.ndarray,
                                       signal_shaped: np.ndarray,
                                       sampling_rate: float = 1000.0,
                                       figsize: Tuple = (12, 6),
                                       save_path: Optional[str] = None):
    """
    绘制频域对比（FFT）。
    
    显示整形前后信号的频谱，验证共振峰是否被抑制。
    
    参数:
        signal_original (np.ndarray): 原始信号
        signal_shaped (np.ndarray): 整形后的信号
        sampling_rate (float): 采样率，单位Hz
        figsize (Tuple): 图表大小
        save_path (Optional[str]): 保存路径
    """
    from scipy.fft import fft, fftfreq
    
    # 确保长度相同
    min_len = min(len(signal_original), len(signal_shaped))
    sig_orig = signal_original[:min_len]
    sig_shaped = signal_shaped[:min_len]
    
    # 计算FFT
    fft_orig = np.abs(fft(sig_orig)) / min_len
    fft_shaped = np.abs(fft(sig_shaped)) / min_len
    
    freqs = fftfreq(min_len, 1/sampling_rate)
    
    # 只显示正频率
    positive_freqs = freqs[:min_len//2]
    fft_orig_positive = fft_orig[:min_len//2]
    fft_shaped_positive = fft_shaped[:min_len//2]
    
    fig, axes = plt.subplots(1, 2, figsize=figsize)
    
    # 线性刻度
    axes[0].plot(positive_freqs, fft_orig_positive, 'b-', 
                label='未整形', linewidth=1.5, alpha=0.8)
    axes[0].plot(positive_freqs, fft_shaped_positive, 'r-', 
                label='整形后', linewidth=1.5, alpha=0.8)
    axes[0].set_xlabel('频率 (Hz)', fontsize=11)
    axes[0].set_ylabel('幅值', fontsize=11)
    axes[0].set_title('频谱对比（线性刻度）', fontsize=12, fontweight='bold')
    axes[0].legend(fontsize=10)
    axes[0].grid(True, alpha=0.3)
    axes[0].set_xlim([0, 50])  # 限制显示范围
    
    # 对数刻度（dB）
    fft_orig_db = 20 * np.log10(fft_orig_positive + 1e-10)
    fft_shaped_db = 20 * np.log10(fft_shaped_positive + 1e-10)
    
    axes[1].plot(positive_freqs, fft_orig_db, 'b-',
                label='未整形', linewidth=1.5, alpha=0.8)
    axes[1].plot(positive_freqs, fft_shaped_db, 'r-',
                label='整形后', linewidth=1.5, alpha=0.8)
    axes[1].set_xlabel('频率 (Hz)', fontsize=11)
    axes[1].set_ylabel('幅值 (dB)', fontsize=11)
    axes[1].set_title('频谱对比（dB刻度）', fontsize=12, fontweight='bold')
    axes[1].legend(fontsize=10)
    axes[1].grid(True, alpha=0.3)
    axes[1].set_xlim([0, 50])
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    plt.show()


def plot_robustness_analysis(frequency_errors: List[float],
                            residual_vibrations: List[float],
                            algorithms: List[str],
                            figsize: Tuple = (10, 6),
                            save_path: Optional[str] = None):
    """
    绘制整形器对频率误差的鲁棒性分析。
    
    参数:
        frequency_errors (List[float]): 频率误差百分比
        residual_vibrations (List[Dict[str, float]]): 各算法的残余振动
                                                     字典列表
        algorithms (List[str]): 算法名列表
        figsize (Tuple): 图表大小
        save_path (Optional[str]): 保存路径
    
    使用示例:
        >>> frequency_errors = [-30, -20, -10, 0, 10, 20, 30]
        >>> vibrations = [
        ...     {'ZV': 0.5, 'ZVD': 0.3, 'ZVDD': 0.2},
        ...     ...
        ... ]
        >>> plot_robustness_analysis(frequency_errors, vibrations, 
        ...                          ['ZV', 'ZVD', 'ZVDD'])
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # 收集各算法的数据
    algo_vibrations = {algo: [] for algo in algorithms}
    
    for vibration_dict in residual_vibrations:
        for algo in algorithms:
            if algo in vibration_dict:
                algo_vibrations[algo].append(vibration_dict[algo])
    
    # 绘制曲线
    colors = ['blue', 'red', 'green', 'orange', 'purple']
    linestyles = ['-', '--', '-.', ':', '-']
    
    for (algo, vibrations), color, linestyle in \
            zip(algo_vibrations.items(), colors, linestyles):
        ax.plot(frequency_errors, vibrations, label=algo,
               linewidth=2, marker='o', color=color, linestyle=linestyle)
    
    ax.set_xlabel('频率误差 (%)', fontsize=12)
    ax.set_ylabel('残余振动幅值', fontsize=12)
    ax.set_title('整形器鲁棒性分析 - 频率误差影响', fontsize=13, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    ax.axvline(x=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    plt.show()


def plot_algorithm_comparison_table(metrics: Dict,
                                   figsize: Tuple = (12, 4),
                                   save_path: Optional[str] = None):
    """
    绘制算法性能对比表。
    
    参数:
        metrics (Dict): 来自compare_algorithms()的结果
        figsize (Tuple): 图表大小
        save_path (Optional[str]): 保存路径
    """
    fig, ax = plt.subplots(figsize=figsize)
    ax.axis('off')
    
    # 收集数据
    algorithms = list(metrics.keys())
    rv_values = [metrics[algo]['residual_vibration'] for algo in algorithms]
    st_values = [metrics[algo]['settling_time'] for algo in algorithms]
    os_values = [metrics[algo]['overshoot'] for algo in algorithms]
    duration_values = [metrics[algo]['shaping_duration'] for algo in algorithms]
    num_pulses = [metrics[algo]['num_impulses'] for algo in algorithms]
    
    # 创建表格数据
    cell_text = []
    for algo in algorithms:
        st_str = f"{st_values[algorithms.index(algo)]:.4f}" \
                if st_values[algorithms.index(algo)] is not None else "N/A"
        
        row = [
            algo,
            f"{rv_values[algorithms.index(algo)]:.6f}",
            st_str,
            f"{os_values[algorithms.index(algo)]:.2f}%",
            f"{duration_values[algorithms.index(algo)]:.6f}",
            str(num_pulses[algorithms.index(algo)])
        ]
        cell_text.append(row)
    
    # 创建表格
    table = ax.table(cellText=cell_text,
                     colLabels=['算法', '残余振动', '稳定时间(s)',
                               '超调(%)', '整形时间(s)', '脉冲数'],
                     cellLoc='center',
                     loc='center',
                     colWidths=[0.15, 0.15, 0.15, 0.15, 0.15, 0.15])
    
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 2)
    
    # 设置表头样式
    for i in range(6):
        table[(0, i)].set_facecolor('#4CAF50')
        table[(0, i)].set_text_props(weight='bold', color='white')
    
    # 设置行颜色
    for i in range(1, len(algorithms) + 1):
        for j in range(6):
            if i % 2 == 0:
                table[(i, j)].set_facecolor('#f0f0f0')
            else:
                table[(i, j)].set_facecolor('#ffffff')
    
    plt.title('算法性能对比表', fontsize=13, fontweight='bold', pad=20)
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    plt.show()


def plot_trajectory_deformation(original_traj: np.ndarray,
                               shaped_traj: np.ndarray,
                               dt: float = 0.001,
                               figsize: Tuple = (12, 8),
                               save_path: Optional[str] = None):
    """
    绘制轨迹变形效果。
    
    参数:
        original_traj (np.ndarray): 原始轨迹
        shaped_traj (np.ndarray): 整形后的轨迹
        dt (float): 时间步长
        figsize (Tuple): 图表大小
        save_path (Optional[str]): 保存路径
    """
    # 确保长度相同
    min_len = min(len(original_traj), len(shaped_traj))
    orig = original_traj[:min_len]
    shaped = shaped_traj[:min_len]
    
    time = np.arange(min_len) * dt
    
    fig, axes = plt.subplots(2, 1, figsize=figsize)
    
    # 原始vs整形轨迹
    axes[0].plot(time, orig, 'b-', label='原始轨迹', linewidth=1.5, alpha=0.8)
    axes[0].plot(time, shaped, 'r--', label='整形轨迹', linewidth=1.5, alpha=0.8)
    axes[0].set_ylabel('轨迹值 (mm)', fontsize=11)
    axes[0].set_title('轨迹对比', fontsize=12, fontweight='bold')
    axes[0].legend(fontsize=10)
    axes[0].grid(True, alpha=0.3)
    
    # 差异（变形量）
    difference = shaped - orig
    axes[1].plot(time, difference, 'purple', linewidth=1, alpha=0.8)
    axes[1].fill_between(time, difference, alpha=0.3, color='purple')
    axes[1].axhline(y=0, color='gray', linestyle='--', linewidth=1)
    axes[1].set_xlabel('时间 (秒)', fontsize=11)
    axes[1].set_ylabel('差值 (mm)', fontsize=11)
    axes[1].set_title('轨迹变形量 (整形轨迹 - 原始轨迹)', fontsize=12, fontweight='bold')
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    plt.show()


def plot_input_and_output(input_signal: np.ndarray,
                         output_signal: np.ndarray,
                         dt: float = 0.001,
                         figsize: Tuple = (12, 6),
                         save_path: Optional[str] = None):
    """
    绘制系统的输入输出对比。
    
    参数:
        input_signal (np.ndarray): 输入信号
        output_signal (np.ndarray): 输出信号
        dt (float): 时间步长
        figsize (Tuple): 图表大小
        save_path (Optional[str]): 保存路径
    """
    # 确保长度相同
    min_len = min(len(input_signal), len(output_signal))
    inp = input_signal[:min_len]
    out = output_signal[:min_len]
    
    time = np.arange(min_len) * dt
    
    fig, axes = plt.subplots(2, 1, figsize=figsize, sharex=True)
    
    # 输入信号
    axes[0].plot(time, inp, 'b-', linewidth=1.5, alpha=0.8)
    axes[0].fill_between(time, inp, alpha=0.2, color='blue')
    axes[0].set_ylabel('输入信号', fontsize=11)
    axes[0].set_title('系统输入', fontsize=12, fontweight='bold')
    axes[0].grid(True, alpha=0.3)
    
    # 输出信号
    axes[1].plot(time, out, 'r-', linewidth=1.5, alpha=0.8)
    axes[1].fill_between(time, out, alpha=0.2, color='red')
    axes[1].set_xlabel('时间 (秒)', fontsize=11)
    axes[1].set_ylabel('输出信号', fontsize=11)
    axes[1].set_title('系统输出（带有振荡响应）', fontsize=12, fontweight='bold')
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    plt.show()
