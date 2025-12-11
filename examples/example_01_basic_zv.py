"""
示例1：ZV脉冲整形基础学习

这个示例演示ZV (Zero Vibration)算法的基本原理和使用方法。

ZV是最简单的脉冲整形算法，产生双脉冲序列。
通过精确计算两个脉冲的时间和幅值，使系统响应在脉冲后的振动为零。

学习点：
1. 理解Input Shaping的基本概念
2. 掌握ZV算法的参数计算
3. 观察脉冲序列和系统响应的关系
"""

import numpy as np
import matplotlib.pyplot as plt
from control.input_shaping import InputShaper
from control.vibration_simulator import VibrationSystem, simulate_system_response
from control.signal_processing import (
    generate_impulse_train,
    convolve_trajectory_with_shaper,
)
from control.vibration_metrics import residual_vibration
from control.visualization import plot_impulse_sequences, plot_input_and_output

# 尝试导入中文字体配置
try:
    from utils import setup_chinese_font
    setup_chinese_font()
except:
    pass


def main():
    print("="*80)
    print("示例1：ZV脉冲整形基础学习")
    print("="*80)
    
    # 系统参数（典型的3D打印机轴参数）
    natural_freq = 10.0  # 自然频率 (rad/s)
    damping_ratio = 0.05  # 低阻尼
    
    print(f"\n系统参数:")
    print(f"  自然频率: {natural_freq:.2f} rad/s ({natural_freq/(2*np.pi):.2f} Hz)")
    print(f"  阻尼比: {damping_ratio}")
    
    # 创建Input Shaper
    shaper = InputShaper(natural_freq, damping_ratio)
    
    # 获取ZV脉冲序列
    times, amps = shaper.zv_shaping()
    
    print(f"\nZV脉冲序列:")
    for i, (t, a) in enumerate(zip(times, amps)):
        print(f"  脉冲{i+1}: 时间={t:.6f}s, 幅值={a:.6f}")
    
    print(f"\n  总脉冲数: {len(times)}")
    print(f"  整形持续时间: {times[-1]:.6f}s")
    print(f"  脉冲幅值和: {sum(amps):.6f}")
    
    # 获取整形器参数
    params = shaper.get_parameters_info()
    print(f"\n整形器信息:")
    print(f"  自然周期: {params['natural_period']:.6f}s")
    print(f"  阻尼振动频率: {params['damped_frequency']:.6f} rad/s")
    print(f"  阻尼周期: {params['damped_period']:.6f}s")
    
    # 生成输入信号
    sampling_rate = 1000.0  # Hz
    dt = 1.0 / sampling_rate
    duration = 1.0  # 秒
    
    # 创建阶跃输入（模拟3D打印机突然启动）
    t_array = np.arange(int(duration * sampling_rate)) * dt
    input_signal = np.ones_like(t_array)  # 恒定速度指令
    
    # 生成整形脉冲
    shaper_signal = generate_impulse_train(
        times, amps, 
        total_duration=times[-1] + 0.01,  # 稍多一点以确保包含所有脉冲
        sampling_rate=sampling_rate
    )
    
    # 整形输入信号
    shaped_input = convolve_trajectory_with_shaper(
        input_signal, shaper_signal, mode='same'
    )
    
    print(f"\n模拟仿真:")
    print(f"  采样率: {sampling_rate:.0f} Hz")
    print(f"  总时长: {duration:.2f}s")
    print(f"  样本数: {len(input_signal)}")
    
    # 仿真系统响应
    print(f"\n  计算未整形系统响应...")
    response_original = simulate_system_response(
        input_signal, natural_freq, damping_ratio, dt
    )
    
    print(f"  计算整形后系统响应...")
    response_shaped = simulate_system_response(
        shaped_input, natural_freq, damping_ratio, dt
    )
    
    # 计算性能指标
    rv_original = residual_vibration(response_original['acceleration'])
    rv_shaped = residual_vibration(response_shaped['acceleration'])
    
    reduction = (1 - rv_shaped / rv_original) * 100 if rv_original > 0 else 0
    
    print(f"\n性能对比:")
    print(f"  未整形残余振动: {rv_original:.6f}")
    print(f"  整形后残余振动: {rv_shaped:.6f}")
    print(f"  振动抑制比: {reduction:.2f}%")
    
    # 绘制结果
    print(f"\n生成可视化图表...")
    
    # 1. 脉冲序列
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(range(len(times)), amps, width=0.6, alpha=0.7,
           color='steelblue', edgecolor='black', linewidth=1.5)
    ax.set_xticks(range(len(times)))
    ax.set_xticklabels([f"{t:.6f}" for t in times], rotation=45)
    ax.set_xlabel('脉冲时间 (秒)', fontsize=12)
    ax.set_ylabel('脉冲幅值', fontsize=12)
    ax.set_title('ZV脉冲序列', fontsize=13, fontweight='bold')
    ax.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_01_zv_impulses.png', dpi=150)
    print(f"  保存: outputs/example_01_zv_impulses.png")
    plt.close()
    
    # 2. 加速度响应对比
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(response_original['time'], response_original['acceleration'],
           'b-', label='未整形', linewidth=1, alpha=0.8)
    ax.plot(response_shaped['time'], response_shaped['acceleration'],
           'r--', label='ZV整形', linewidth=1, alpha=0.8)
    ax.set_xlabel('时间 (秒)', fontsize=12)
    ax.set_ylabel('加速度 (mm/s²)', fontsize=12)
    ax.set_title('系统加速度响应对比', fontsize=13, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_01_acceleration.png', dpi=150)
    print(f"  保存: outputs/example_01_acceleration.png")
    plt.close()
    
    # 3. 位置响应对比
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(response_original['time'], response_original['position'],
           'b-', label='未整形', linewidth=1.5, alpha=0.8)
    ax.plot(response_shaped['time'], response_shaped['position'],
           'r--', label='ZV整形', linewidth=1.5, alpha=0.8)
    ax.set_xlabel('时间 (秒)', fontsize=12)
    ax.set_ylabel('位置 (mm)', fontsize=12)
    ax.set_title('系统位置响应对比', fontsize=13, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_01_position.png', dpi=150)
    print(f"  保存: outputs/example_01_position.png")
    plt.close()
    
    # 4. 输入信号对比
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(t_array[:200], input_signal[:200],
           'b-', label='原始输入', linewidth=1.5, alpha=0.8)
    ax.plot(t_array[:200], shaped_input[:200],
           'r--', label='整形后输入', linewidth=1.5, alpha=0.8)
    ax.set_xlabel('时间 (秒)', fontsize=12)
    ax.set_ylabel('输入信号', fontsize=12)
    ax.set_title('输入信号对比（前0.2秒）', fontsize=13, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_01_input_signal.png', dpi=150)
    print(f"  保存: outputs/example_01_input_signal.png")
    plt.close()
    
    print("\n" + "="*80)
    print("示例1完成！")
    print("="*80)
    print("\n学习总结:")
    print("1. ZV算法产生2个脉冲，是最简单的整形方法")
    print(f"2. 脉冲间隔为 {times[1]:.6f}s（一个半周期）")
    print(f"3. 通过整形，振动降低了 {reduction:.1f}%")
    print("4. ZV算法对频率参数误差的鲁棒性有限，但足够简单")
    print("5. 可以看到整形会延迟响应，但显著抑制振动")


if __name__ == '__main__':
    main()
