"""
Input Shaping 演示脚本

本脚本演示Input Shaping算法在振动控制中的应用效果。
通过四个场景对比展示不同整形算法的性能：

场景1: 简单阶跃运动 - 展示脉冲序列和振动抑制
场景2: 梯形速度轨迹跟踪 - 实际运动控制场景
场景3: 参数鲁棒性测试 - 频率偏差下的性能对比
场景4: 多频率系统 - 单模态vs多模态整形

使用方法：
    python examples/demo_input_shaping.py

输出：
    - 控制台打印详细的仿真参数和结果
    - 在 outputs/ 目录下生成PNG图像文件
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 导入项目模块
from utils.input_shaping import (
    ZVShaper, ZVDShaper, ZVDDShaper,
    MultiModeShaper,
    create_shaper,
    calculate_shaping_parameters,
    compare_shapers
)
from utils.signal_shaper import (
    InputShaper, 
    TrajectoryGenerator,
    shape_trajectory
)
from utils.vibration_dynamics import (
    VibrationSystem,
    MultiModeVibrationSystem,
    compute_vibration_metrics
)

# 尝试配置中文字体
try:
    from utils.plot_config import setup_chinese_font
    setup_chinese_font()
except Exception as e:
    print(f"警告: 无法配置中文字体: {e}")
    print("图表将使用英文标签")


def ensure_output_dir() -> Path:
    """
    确保输出目录存在
    
    返回:
        输出目录的Path对象
    """
    output_dir = project_root / "outputs"
    output_dir.mkdir(exist_ok=True)
    return output_dir


def print_section_header(title: str) -> None:
    """打印分节标题"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def demo_scenario1_step_response():
    """
    场景1：简单阶跃运动
    
    演示内容：
    1. 不同整形算法的脉冲序列
    2. 整形后的阶跃响应
    3. 振动抑制效果对比
    4. FFT频谱分析
    """
    print_section_header("场景1: 简单阶跃运动演示")
    
    # 系统参数
    fn = 30.0  # 固有频率 30Hz
    zeta = 0.05  # 阻尼比 5%
    
    print(f"\n系统参数:")
    print(f"  固有频率: {fn} Hz")
    print(f"  阻尼比: {zeta}")
    
    # 计算并显示整形参数
    params = calculate_shaping_parameters(fn, zeta)
    print(f"\n计算参数:")
    print(f"  阻尼周期 T_d: {params['T_d']*1000:.2f} ms")
    print(f"  衰减因子 K: {params['K']:.4f}")
    
    # 创建振动系统
    system = VibrationSystem(fn, zeta)
    
    # 创建整形器
    shapers = {
        '无整形': None,
        'ZV': ZVShaper(fn, zeta),
        'ZVD': ZVDShaper(fn, zeta),
        'ZVDD': ZVDDShaper(fn, zeta)
    }
    
    # 打印脉冲参数
    print(f"\n各整形器脉冲参数:")
    for name, shaper in shapers.items():
        if shaper is not None:
            times = shaper.get_pulse_times()
            amps = shaper.get_pulse_amplitudes()
            print(f"\n  {name}:")
            print(f"    脉冲数: {len(times)}")
            print(f"    持续时间: {shaper.get_total_duration()*1000:.2f} ms")
            for i, (t, a) in enumerate(zip(times, amps)):
                print(f"    脉冲{i+1}: t={t*1000:.3f}ms, A={a:.4f}")
    
    # 仿真参数
    dt = 0.0001  # 0.1ms采样
    t_final = 0.3  # 300ms
    time = np.arange(0, t_final, dt)
    
    # 存储结果
    results = {}
    
    # 对每种方法进行仿真
    for name, shaper in shapers.items():
        if shaper is None:
            # 无整形：直接阶跃输入
            input_signal = np.ones_like(time)
        else:
            # 整形后的输入
            input_shaper = InputShaper(shaper)
            _, shaped_step = input_shaper.shape_step_command(1.0, dt, t_final)
            # 对齐长度
            if len(shaped_step) < len(time):
                input_signal = np.zeros_like(time)
                input_signal[:len(shaped_step)] = shaped_step
            else:
                input_signal = shaped_step[:len(time)]
        
        # 仿真
        pos, vel, acc = system.simulate_motion(time, input_signal)
        
        # 计算性能指标
        metrics = compute_vibration_metrics(time, pos, steady_state=1.0)
        
        results[name] = {
            'time': time,
            'input': input_signal,
            'position': pos,
            'velocity': vel,
            'metrics': metrics
        }
        
        print(f"\n{name} 性能指标:")
        print(f"  峰值振动: {metrics['peak_vibration']:.4f}")
        print(f"  超调量: {metrics['overshoot_percent']:.2f}%")
        print(f"  稳定时间: {metrics['settling_time']*1000:.1f} ms")
    
    # 绘图
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('场景1: 阶跃响应 - Input Shaping效果对比', fontsize=14, fontweight='bold')
    
    colors = {'无整形': 'red', 'ZV': 'blue', 'ZVD': 'green', 'ZVDD': 'purple'}
    
    # 子图1: 位置响应
    ax1 = axes[0, 0]
    for name, data in results.items():
        ax1.plot(data['time']*1000, data['position'], 
                label=name, color=colors[name], linewidth=1.5)
    ax1.axhline(y=1.0, color='black', linestyle='--', linewidth=0.8, label='目标')
    ax1.set_xlabel('时间 (ms)')
    ax1.set_ylabel('位置')
    ax1.set_title('位置响应对比')
    ax1.legend(loc='lower right')
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim([0, 200])
    
    # 子图2: 整形输入信号
    ax2 = axes[0, 1]
    for name, data in results.items():
        ax2.plot(data['time']*1000, data['input'], 
                label=name, color=colors[name], linewidth=1.5)
    ax2.set_xlabel('时间 (ms)')
    ax2.set_ylabel('输入信号')
    ax2.set_title('整形后的输入指令')
    ax2.legend(loc='lower right')
    ax2.grid(True, alpha=0.3)
    ax2.set_xlim([0, 100])
    
    # 子图3: FFT频谱
    ax3 = axes[1, 0]
    for name, data in results.items():
        freq, mag = system.compute_fft(data['time'], data['position'] - 1.0)
        # 限制频率范围
        freq_mask = freq <= 100
        ax3.semilogy(freq[freq_mask], mag[freq_mask] + 1e-10, 
                    label=name, color=colors[name], linewidth=1.5)
    ax3.axvline(x=fn, color='black', linestyle='--', linewidth=0.8, label=f'fn={fn}Hz')
    ax3.set_xlabel('频率 (Hz)')
    ax3.set_ylabel('幅度 (对数)')
    ax3.set_title('残余振动FFT频谱')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # 子图4: 脉冲序列可视化
    ax4 = axes[1, 1]
    y_offset = 0
    for name, shaper in shapers.items():
        if shaper is not None:
            times = shaper.get_pulse_times() * 1000
            amps = shaper.get_pulse_amplitudes()
            markerline, stemlines, baseline = ax4.stem(
                times, amps + y_offset, linefmt='-', markerfmt='o', basefmt=' ', label=name
            )
            plt.setp(markerline, color=colors[name])
            plt.setp(stemlines, color=colors[name])
            y_offset += 0.05
    ax4.set_xlabel('时间 (ms)')
    ax4.set_ylabel('脉冲幅度')
    ax4.set_title('整形器脉冲序列')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = ensure_output_dir()
    fig.savefig(output_dir / 'scenario1_step_response.png', dpi=150, bbox_inches='tight')
    print(f"\n图像已保存: {output_dir / 'scenario1_step_response.png'}")
    
    plt.close(fig)
    
    return results


def demo_scenario2_trajectory_tracking():
    """
    场景2：轨迹跟踪（梯形速度曲线）
    
    演示内容：
    1. 原始轨迹 vs 整形后轨迹
    2. 位置、速度、加速度曲线对比
    3. 负载振动对比
    """
    print_section_header("场景2: 梯形速度轨迹跟踪演示")
    
    # 系统参数
    fn = 25.0  # 固有频率 25Hz
    zeta = 0.03  # 阻尼比 3%
    
    # 轨迹参数
    distance = 100.0  # mm
    max_velocity = 200.0  # mm/s
    acceleration = 1000.0  # mm/s^2
    dt = 0.0001
    
    print(f"\n系统参数:")
    print(f"  固有频率: {fn} Hz")
    print(f"  阻尼比: {zeta}")
    print(f"\n轨迹参数:")
    print(f"  行程: {distance} mm")
    print(f"  最大速度: {max_velocity} mm/s")
    print(f"  加速度: {acceleration} mm/s²")
    
    # 生成梯形速度轨迹
    time_traj, pos_traj, vel_traj, acc_traj = TrajectoryGenerator.generate_trapezoidal_velocity(
        distance=distance,
        max_velocity=max_velocity,
        acceleration=acceleration,
        dt=dt
    )
    
    print(f"\n轨迹时长: {time_traj[-1]*1000:.1f} ms")
    
    # 创建振动系统
    system = VibrationSystem(fn, zeta)
    
    # 创建整形器
    shaper_types = ['ZV', 'ZVD', 'ZVDD']
    shapers = {name: InputShaper(natural_frequency=fn, damping_ratio=zeta, shaper_type=name) 
               for name in shaper_types}
    
    # 扩展仿真时间以观察振动衰减
    t_extend = 0.3  # 额外300ms
    t_total = time_traj[-1] + t_extend
    time_sim = np.arange(0, t_total, dt)
    
    # 将轨迹扩展到仿真时间
    def extend_trajectory(traj, target_len, final_value):
        extended = np.zeros(target_len)
        extended[:len(traj)] = traj
        extended[len(traj):] = final_value
        return extended
    
    pos_traj_ext = extend_trajectory(pos_traj, len(time_sim), distance)
    vel_traj_ext = extend_trajectory(vel_traj, len(time_sim), 0)
    acc_traj_ext = extend_trajectory(acc_traj, len(time_sim), 0)
    
    # 存储结果
    results = {'无整形': {'trajectory': pos_traj_ext}}
    
    # 对加速度指令进行仿真（假设输入是加速度指令）
    # 将轨迹位置作为指令输入
    pos_unshaped, vel_unshaped, _ = system.simulate_motion(time_sim, pos_traj_ext / distance)
    pos_unshaped *= distance
    vel_unshaped *= distance
    
    results['无整形']['position'] = pos_unshaped
    results['无整形']['velocity'] = vel_unshaped
    
    # 整形后的轨迹
    for name, shaper in shapers.items():
        # 对位置轨迹进行整形
        shaped_time, shaped_pos = shaper.shape_trajectory(time_traj, pos_traj)
        
        # 扩展整形后的轨迹
        shaped_pos_ext = extend_trajectory(shaped_pos, len(time_sim), distance)
        
        # 仿真
        pos_out, vel_out, _ = system.simulate_motion(time_sim, shaped_pos_ext / distance)
        pos_out *= distance
        vel_out *= distance
        
        results[name] = {
            'trajectory': shaped_pos_ext,
            'position': pos_out,
            'velocity': vel_out
        }
    
    # 计算并打印性能指标
    print(f"\n振动性能对比:")
    print(f"{'方法':<10} {'峰值振动(mm)':<15} {'稳定时间(ms)':<15}")
    print("-" * 40)
    
    for name, data in results.items():
        metrics = compute_vibration_metrics(time_sim, data['position'], distance)
        print(f"{name:<10} {metrics['peak_vibration']:.4f}{'':<10} {metrics['settling_time']*1000:.1f}")
    
    # 绘图
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('场景2: 梯形速度轨迹跟踪 - 振动控制效果', fontsize=14, fontweight='bold')
    
    colors = {'无整形': 'red', 'ZV': 'blue', 'ZVD': 'green', 'ZVDD': 'purple'}
    
    # 子图1: 位置响应
    ax1 = axes[0, 0]
    ax1.plot(time_sim*1000, pos_traj_ext, 'k--', linewidth=2, label='目标轨迹', alpha=0.5)
    for name, data in results.items():
        ax1.plot(time_sim*1000, data['position'], 
                label=name, color=colors[name], linewidth=1.2)
    ax1.set_xlabel('时间 (ms)')
    ax1.set_ylabel('位置 (mm)')
    ax1.set_title('位置响应')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # 子图2: 位置误差（放大视图）
    ax2 = axes[0, 1]
    for name, data in results.items():
        error = data['position'] - pos_traj_ext
        ax2.plot(time_sim*1000, error, 
                label=name, color=colors[name], linewidth=1.2)
    ax2.set_xlabel('时间 (ms)')
    ax2.set_ylabel('位置误差 (mm)')
    ax2.set_title('轨迹跟踪误差')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    
    # 子图3: 速度响应
    ax3 = axes[1, 0]
    ax3.plot(time_sim*1000, vel_traj_ext, 'k--', linewidth=2, label='目标速度', alpha=0.5)
    for name, data in results.items():
        ax3.plot(time_sim*1000, data['velocity'], 
                label=name, color=colors[name], linewidth=1.2)
    ax3.set_xlabel('时间 (ms)')
    ax3.set_ylabel('速度 (mm/s)')
    ax3.set_title('速度响应')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # 子图4: 终点附近放大
    ax4 = axes[1, 1]
    t_start = time_traj[-1] * 1000 - 50  # 运动结束前50ms
    t_end = time_traj[-1] * 1000 + 200  # 运动结束后200ms
    mask = (time_sim*1000 >= t_start) & (time_sim*1000 <= t_end)
    
    ax4.axhline(y=distance, color='black', linestyle='--', linewidth=1, label='目标位置')
    for name, data in results.items():
        ax4.plot(time_sim[mask]*1000, data['position'][mask], 
                label=name, color=colors[name], linewidth=1.5)
    ax4.set_xlabel('时间 (ms)')
    ax4.set_ylabel('位置 (mm)')
    ax4.set_title('终点附近位置响应（放大）')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = ensure_output_dir()
    fig.savefig(output_dir / 'scenario2_trajectory_tracking.png', dpi=150, bbox_inches='tight')
    print(f"\n图像已保存: {output_dir / 'scenario2_trajectory_tracking.png'}")
    
    plt.close(fig)
    
    return results


def demo_scenario3_robustness_test():
    """
    场景3：参数鲁棒性测试
    
    演示内容：
    1. 固有频率±10%偏差下的性能
    2. 不同Shaping算法的鲁棒性对比
    3. 灵敏度曲线
    """
    print_section_header("场景3: 参数鲁棒性测试")
    
    # 设计频率（整形器设计基于此频率）
    fn_design = 30.0
    zeta = 0.05
    
    print(f"\n设计参数:")
    print(f"  设计频率: {fn_design} Hz")
    print(f"  阻尼比: {zeta}")
    
    # 创建整形器（基于设计频率）
    shapers = {
        'ZV': ZVShaper(fn_design, zeta),
        'ZVD': ZVDShaper(fn_design, zeta),
        'ZVDD': ZVDDShaper(fn_design, zeta)
    }
    
    # 频率偏差范围
    freq_deviations = np.linspace(-0.20, 0.20, 41)  # -20% 到 +20%
    actual_frequencies = fn_design * (1 + freq_deviations)
    
    # 仿真参数
    dt = 0.0001
    t_final = 0.3
    time = np.arange(0, t_final, dt)
    
    # 存储结果
    results = {name: [] for name in shapers.keys()}
    results['无整形'] = []
    
    print(f"\n测试频率偏差范围: {freq_deviations[0]*100:.0f}% 到 {freq_deviations[-1]*100:.0f}%")
    print(f"测试点数: {len(freq_deviations)}")
    
    # 对每个实际频率进行测试
    for fn_actual in actual_frequencies:
        # 创建实际系统（可能与设计频率不同）
        system = VibrationSystem(fn_actual, zeta)
        
        # 无整形情况
        input_unshaped = np.ones_like(time)
        pos_unshaped, _, _ = system.simulate_motion(time, input_unshaped)
        metrics_unshaped = compute_vibration_metrics(time, pos_unshaped, 1.0)
        results['无整形'].append(metrics_unshaped['peak_vibration'])
        
        # 各整形方法
        for name, shaper in shapers.items():
            input_shaper = InputShaper(shaper)
            _, shaped_step = input_shaper.shape_step_command(1.0, dt, t_final)
            
            if len(shaped_step) < len(time):
                input_shaped = np.zeros_like(time)
                input_shaped[:len(shaped_step)] = shaped_step
            else:
                input_shaped = shaped_step[:len(time)]
            
            pos_shaped, _, _ = system.simulate_motion(time, input_shaped)
            metrics_shaped = compute_vibration_metrics(time, pos_shaped, 1.0)
            results[name].append(metrics_shaped['peak_vibration'])
    
    # 转换为numpy数组
    for name in results:
        results[name] = np.array(results[name])
    
    # 打印关键结果
    print(f"\n在频率偏差±10%范围内的最大残余振动:")
    mask_10 = np.abs(freq_deviations) <= 0.10
    for name in ['无整形', 'ZV', 'ZVD', 'ZVDD']:
        max_vib = np.max(results[name][mask_10])
        print(f"  {name}: {max_vib:.4f}")
    
    # 绘图
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('场景3: 参数鲁棒性测试 - 频率偏差影响', fontsize=14, fontweight='bold')
    
    colors = {'无整形': 'red', 'ZV': 'blue', 'ZVD': 'green', 'ZVDD': 'purple'}
    
    # 子图1: 残余振动 vs 频率偏差
    ax1 = axes[0, 0]
    for name in ['无整形', 'ZV', 'ZVD', 'ZVDD']:
        ax1.plot(freq_deviations*100, results[name], 
                label=name, color=colors[name], linewidth=2)
    ax1.axvline(x=0, color='black', linestyle='--', linewidth=0.8)
    ax1.axvline(x=-10, color='gray', linestyle=':', linewidth=0.8)
    ax1.axvline(x=10, color='gray', linestyle=':', linewidth=0.8)
    ax1.set_xlabel('频率偏差 (%)')
    ax1.set_ylabel('残余振动幅度')
    ax1.set_title('残余振动 vs 频率偏差')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim([-20, 20])
    
    # 子图2: 对数刻度
    ax2 = axes[0, 1]
    for name in ['无整形', 'ZV', 'ZVD', 'ZVDD']:
        ax2.semilogy(freq_deviations*100, results[name] + 1e-6, 
                    label=name, color=colors[name], linewidth=2)
    ax2.axvline(x=0, color='black', linestyle='--', linewidth=0.8)
    ax2.axhline(y=0.05, color='gray', linestyle=':', linewidth=0.8, label='5%阈值')
    ax2.set_xlabel('频率偏差 (%)')
    ax2.set_ylabel('残余振动幅度 (对数)')
    ax2.set_title('残余振动 vs 频率偏差 (对数刻度)')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    ax2.set_xlim([-20, 20])
    
    # 子图3: 振动抑制比例
    ax3 = axes[1, 0]
    for name in ['ZV', 'ZVD', 'ZVDD']:
        suppression = (results['无整形'] - results[name]) / results['无整形'] * 100
        ax3.plot(freq_deviations*100, suppression, 
                label=name, color=colors[name], linewidth=2)
    ax3.axhline(y=90, color='gray', linestyle='--', linewidth=0.8, label='90%抑制')
    ax3.axvline(x=-10, color='gray', linestyle=':', linewidth=0.8)
    ax3.axvline(x=10, color='gray', linestyle=':', linewidth=0.8)
    ax3.set_xlabel('频率偏差 (%)')
    ax3.set_ylabel('振动抑制 (%)')
    ax3.set_title('振动抑制效果 vs 频率偏差')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    ax3.set_xlim([-20, 20])
    ax3.set_ylim([0, 105])
    
    # 子图4: 灵敏度曲线对比
    ax4 = axes[1, 1]
    freq_range = (fn_design * 0.5, fn_design * 1.5)
    for name, shaper in shapers.items():
        freqs, sensitivity = shaper.get_sensitivity_curve(freq_range, 200)
        ax4.plot(freqs, sensitivity, label=name, color=colors[name], linewidth=2)
    ax4.axvline(x=fn_design, color='black', linestyle='--', linewidth=0.8, label=f'fn={fn_design}Hz')
    ax4.set_xlabel('频率 (Hz)')
    ax4.set_ylabel('灵敏度')
    ax4.set_title('整形器灵敏度曲线')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = ensure_output_dir()
    fig.savefig(output_dir / 'scenario3_robustness_test.png', dpi=150, bbox_inches='tight')
    print(f"\n图像已保存: {output_dir / 'scenario3_robustness_test.png'}")
    
    plt.close(fig)
    
    return results


def demo_scenario4_multimode():
    """
    场景4：多频率系统
    
    演示内容：
    1. 两个独立振动频率的系统
    2. 单模态整形 vs 多模态整形
    3. FFT频谱对比
    """
    print_section_header("场景4: 多频率系统演示")
    
    # 系统参数：两个振动模态
    fn1 = 25.0  # 第一模态 25Hz
    fn2 = 45.0  # 第二模态 45Hz
    zeta1 = 0.03
    zeta2 = 0.05
    
    print(f"\n多模态系统参数:")
    print(f"  模态1: fn={fn1}Hz, zeta={zeta1}")
    print(f"  模态2: fn={fn2}Hz, zeta={zeta2}")
    
    # 创建多模态系统
    multi_system = MultiModeVibrationSystem(
        frequencies=[fn1, fn2],
        damping_ratios=[zeta1, zeta2],
        mode_weights=[0.6, 0.4]  # 第一模态占60%
    )
    
    # 创建整形器
    # 单模态整形器（只针对第一个频率）
    single_shaper_zv = ZVShaper(fn1, zeta1)
    single_shaper_zvd = ZVDShaper(fn1, zeta1)
    
    # 多模态整形器
    multi_shaper_zv = MultiModeShaper([fn1, fn2], [zeta1, zeta2], 'ZV')
    multi_shaper_zvd = MultiModeShaper([fn1, fn2], [zeta1, zeta2], 'ZVD')
    
    print(f"\n整形器脉冲数:")
    print(f"  单模态ZV: {len(single_shaper_zv.pulses)}")
    print(f"  单模态ZVD: {len(single_shaper_zvd.pulses)}")
    print(f"  多模态ZV: {len(multi_shaper_zv.pulses)}")
    print(f"  多模态ZVD: {len(multi_shaper_zvd.pulses)}")
    
    # 仿真参数
    dt = 0.0001
    t_final = 0.4
    time = np.arange(0, t_final, dt)
    
    # 准备各种输入
    input_unshaped = np.ones_like(time)
    
    def prepare_shaped_input(shaper, dt, t_final):
        """准备整形后的输入"""
        input_shaper = InputShaper(shaper)
        _, shaped = input_shaper.shape_step_command(1.0, dt, t_final)
        result = np.zeros(int(t_final/dt))
        result[:min(len(shaped), len(result))] = shaped[:min(len(shaped), len(result))]
        return result
    
    # 生成所有输入
    inputs = {
        '无整形': input_unshaped,
        '单模态ZV': prepare_shaped_input(single_shaper_zv, dt, t_final),
        '单模态ZVD': prepare_shaped_input(single_shaper_zvd, dt, t_final),
        '多模态ZV': prepare_shaped_input(multi_shaper_zv, dt, t_final),
        '多模态ZVD': prepare_shaped_input(multi_shaper_zvd, dt, t_final)
    }
    
    # 仿真
    results = {}
    for name, input_signal in inputs.items():
        pos, vel, _ = multi_system.simulate_motion(time, input_signal)
        metrics = compute_vibration_metrics(time, pos, 1.0)
        results[name] = {
            'input': input_signal,
            'position': pos,
            'velocity': vel,
            'metrics': metrics
        }
    
    # 打印性能指标
    print(f"\n振动性能对比:")
    print(f"{'方法':<15} {'峰值振动':<12} {'稳定时间(ms)':<15}")
    print("-" * 45)
    for name, data in results.items():
        m = data['metrics']
        print(f"{name:<15} {m['peak_vibration']:.4f}{'':<7} {m['settling_time']*1000:.1f}")
    
    # 绘图
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('场景4: 多频率系统 - 单模态 vs 多模态整形', fontsize=14, fontweight='bold')
    
    colors = {
        '无整形': 'red', 
        '单模态ZV': 'blue', 
        '单模态ZVD': 'cyan',
        '多模态ZV': 'green', 
        '多模态ZVD': 'purple'
    }
    
    # 子图1: 位置响应
    ax1 = axes[0, 0]
    for name, data in results.items():
        ax1.plot(time*1000, data['position'], 
                label=name, color=colors[name], linewidth=1.2)
    ax1.axhline(y=1.0, color='black', linestyle='--', linewidth=0.8)
    ax1.set_xlabel('时间 (ms)')
    ax1.set_ylabel('位置')
    ax1.set_title('位置响应对比')
    ax1.legend(loc='lower right', fontsize=8)
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim([0, 300])
    
    # 子图2: 残余振动（放大）
    ax2 = axes[0, 1]
    for name, data in results.items():
        residual = data['position'] - 1.0
        ax2.plot(time*1000, residual, 
                label=name, color=colors[name], linewidth=1.2)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax2.set_xlabel('时间 (ms)')
    ax2.set_ylabel('残余振动')
    ax2.set_title('残余振动对比')
    ax2.legend(loc='upper right', fontsize=8)
    ax2.grid(True, alpha=0.3)
    ax2.set_xlim([0, 300])
    
    # 子图3: FFT频谱
    ax3 = axes[1, 0]
    for name, data in results.items():
        residual = data['position'] - 1.0
        n = len(residual)
        fft_result = np.fft.fft(residual)
        frequencies = np.fft.fftfreq(n, dt)
        positive_mask = frequencies > 0
        frequencies = frequencies[positive_mask]
        magnitude = np.abs(fft_result[positive_mask]) * 2 / n
        
        freq_mask = frequencies <= 80
        ax3.semilogy(frequencies[freq_mask], magnitude[freq_mask] + 1e-10, 
                    label=name, color=colors[name], linewidth=1.2)
    
    ax3.axvline(x=fn1, color='gray', linestyle='--', linewidth=0.8, label=f'fn1={fn1}Hz')
    ax3.axvline(x=fn2, color='gray', linestyle=':', linewidth=0.8, label=f'fn2={fn2}Hz')
    ax3.set_xlabel('频率 (Hz)')
    ax3.set_ylabel('幅度 (对数)')
    ax3.set_title('FFT频谱对比')
    ax3.legend(loc='upper right', fontsize=8)
    ax3.grid(True, alpha=0.3)
    
    # 子图4: 灵敏度曲线
    ax4 = axes[1, 1]
    freq_range = (15, 60)
    
    # 单模态整形器
    freqs, sens = single_shaper_zvd.get_sensitivity_curve(freq_range, 200)
    ax4.plot(freqs, sens, label='单模态ZVD', color='cyan', linewidth=2)
    
    # 多模态整形器
    freqs, sens = multi_shaper_zvd.get_sensitivity_curve(freq_range, 200)
    ax4.plot(freqs, sens, label='多模态ZVD', color='purple', linewidth=2)
    
    ax4.axvline(x=fn1, color='gray', linestyle='--', linewidth=0.8)
    ax4.axvline(x=fn2, color='gray', linestyle=':', linewidth=0.8)
    ax4.set_xlabel('频率 (Hz)')
    ax4.set_ylabel('灵敏度')
    ax4.set_title('整形器灵敏度曲线')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = ensure_output_dir()
    fig.savefig(output_dir / 'scenario4_multimode.png', dpi=150, bbox_inches='tight')
    print(f"\n图像已保存: {output_dir / 'scenario4_multimode.png'}")
    
    plt.close(fig)
    
    return results


def create_summary_figure():
    """
    创建汇总图表
    
    展示所有场景的关键结果。
    """
    print_section_header("生成汇总图表")
    
    # 系统参数
    fn = 30.0
    zeta = 0.05
    
    # 创建整形器
    shapers = {
        'ZV': ZVShaper(fn, zeta),
        'ZVD': ZVDShaper(fn, zeta),
        'ZVDD': ZVDDShaper(fn, zeta)
    }
    
    # 创建振动系统
    system = VibrationSystem(fn, zeta)
    
    # 仿真参数
    dt = 0.0001
    t_final = 0.2
    time = np.arange(0, t_final, dt)
    
    # 绘图
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    fig.suptitle('Input Shaping算法总结 - ZV/ZVD/ZVDD对比', fontsize=14, fontweight='bold')
    
    colors = {'ZV': 'blue', 'ZVD': 'green', 'ZVDD': 'purple'}
    
    # 第一行：脉冲序列和时域响应
    for idx, (name, shaper) in enumerate(shapers.items()):
        ax = axes[0, idx]
        
        # 脉冲序列
        times = shaper.get_pulse_times() * 1000
        amps = shaper.get_pulse_amplitudes()
        markerline, stemlines, baseline = ax.stem(times, amps, linefmt='-', markerfmt='o', basefmt=' ')
        plt.setp(markerline, color=colors[name])
        plt.setp(stemlines, color=colors[name])
        
        # 标注
        for t, a in zip(times, amps):
            ax.annotate(f'{a:.3f}', (t, a), textcoords="offset points", 
                       xytext=(0, 5), ha='center', fontsize=8)
        
        ax.set_xlabel('时间 (ms)')
        ax.set_ylabel('脉冲幅度')
        ax.set_title(f'{name} 脉冲序列\n({len(times)}个脉冲, {shaper.get_total_duration()*1000:.2f}ms)')
        ax.grid(True, alpha=0.3)
        ax.set_ylim([0, 0.6])
    
    # 第二行：阶跃响应和灵敏度曲线
    # 子图4: 阶跃响应对比
    ax4 = axes[1, 0]
    
    # 无整形
    input_unshaped = np.ones_like(time)
    pos_unshaped, _, _ = system.simulate_motion(time, input_unshaped)
    ax4.plot(time*1000, pos_unshaped, 'r-', linewidth=1.5, label='无整形')
    
    for name, shaper in shapers.items():
        input_shaper = InputShaper(shaper)
        _, shaped_step = input_shaper.shape_step_command(1.0, dt, t_final)
        input_shaped = np.zeros_like(time)
        input_shaped[:min(len(shaped_step), len(time))] = shaped_step[:min(len(shaped_step), len(time))]
        
        pos_shaped, _, _ = system.simulate_motion(time, input_shaped)
        ax4.plot(time*1000, pos_shaped, color=colors[name], linewidth=1.5, label=name)
    
    ax4.axhline(y=1.0, color='black', linestyle='--', linewidth=0.8)
    ax4.set_xlabel('时间 (ms)')
    ax4.set_ylabel('位置')
    ax4.set_title('阶跃响应对比')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    ax4.set_xlim([0, 150])
    
    # 子图5: 灵敏度曲线
    ax5 = axes[1, 1]
    freq_range = (fn * 0.5, fn * 1.5)
    
    for name, shaper in shapers.items():
        freqs, sensitivity = shaper.get_sensitivity_curve(freq_range, 200)
        ax5.plot(freqs, sensitivity, color=colors[name], linewidth=2, label=name)
    
    ax5.axvline(x=fn, color='black', linestyle='--', linewidth=0.8, label=f'fn={fn}Hz')
    ax5.set_xlabel('频率 (Hz)')
    ax5.set_ylabel('灵敏度')
    ax5.set_title('灵敏度曲线')
    ax5.legend()
    ax5.grid(True, alpha=0.3)
    
    # 子图6: 性能对比表格
    ax6 = axes[1, 2]
    ax6.axis('off')
    
    # 创建表格数据
    table_data = [
        ['指标', 'ZV', 'ZVD', 'ZVDD'],
        ['脉冲数', '2', '3', '4'],
        ['延迟时间', f'{shapers["ZV"].get_total_duration()*1000:.1f}ms', 
                   f'{shapers["ZVD"].get_total_duration()*1000:.1f}ms',
                   f'{shapers["ZVDD"].get_total_duration()*1000:.1f}ms'],
        ['鲁棒性', '低', '中', '高'],
        ['适用场景', '精确模型', '一般场景', '高不确定性']
    ]
    
    table = ax6.table(cellText=table_data,
                     cellLoc='center',
                     loc='center',
                     colWidths=[0.25, 0.25, 0.25, 0.25])
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1.2, 1.8)
    
    # 设置表头样式
    for i in range(4):
        table[(0, i)].set_facecolor('#4472C4')
        table[(0, i)].set_text_props(color='white', fontweight='bold')
    
    ax6.set_title('性能对比', fontweight='bold', pad=20)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = ensure_output_dir()
    fig.savefig(output_dir / 'input_shaping_summary.png', dpi=150, bbox_inches='tight')
    print(f"\n图像已保存: {output_dir / 'input_shaping_summary.png'}")
    
    plt.close(fig)


def main():
    """
    主函数
    
    依次运行所有演示场景。
    """
    print("\n" + "=" * 70)
    print("  Input Shaping 算法演示程序")
    print("  用于3D打印机振动控制的学习和调试")
    print("=" * 70)
    
    # 确保输出目录存在
    output_dir = ensure_output_dir()
    print(f"\n输出目录: {output_dir}")
    
    try:
        # 运行各场景演示
        demo_scenario1_step_response()
        demo_scenario2_trajectory_tracking()
        demo_scenario3_robustness_test()
        demo_scenario4_multimode()
        
        # 生成汇总图表
        create_summary_figure()
        
        print_section_header("演示完成")
        print(f"\n所有图像已保存到: {output_dir}/")
        print("\n生成的文件:")
        for f in sorted(output_dir.glob('*.png')):
            print(f"  - {f.name}")
        
        print("\n" + "=" * 70)
        print("  学习要点:")
        print("=" * 70)
        print("""
1. ZV整形器: 最简单，2个脉冲，响应最快，但对频率敏感
2. ZVD整形器: 3个脉冲，对±10%频率偏差有较好鲁棒性
3. ZVDD整形器: 4个脉冲，最高鲁棒性，但响应时间最长
4. 多模态整形: 可同时抑制多个共振频率
5. 权衡: 鲁棒性 vs 响应时间，根据实际需求选择
        """)
        
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
