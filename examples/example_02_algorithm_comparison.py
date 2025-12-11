"""
示例2：整形算法对比（ZV、ZVD、ZVDD）

比较不同算法的脉冲序列和性能指标。

算法特点：
- ZV: 最简单，2个脉冲，容错性差
- ZVD: 中等复杂，3个脉冲，容错性好
- ZVDD: 最复杂，4个脉冲，容错性最好
"""

import numpy as np
import matplotlib.pyplot as plt
from control.input_shaping import InputShaper
from control.vibration_simulator import simulate_system_response
from control.signal_processing import (
    generate_impulse_train,
    convolve_trajectory_with_shaper,
)
from control.vibration_metrics import (
    residual_vibration,
    compare_algorithms,
    print_metrics_table,
)

try:
    from utils import setup_chinese_font
    setup_chinese_font()
except:
    pass


def main():
    print("="*80)
    print("示例2：整形算法对比")
    print("="*80)
    
    # 系统参数
    natural_freq = 10.0
    damping_ratio = 0.05
    
    print(f"\n系统参数:")
    print(f"  自然频率: {natural_freq:.2f} rad/s")
    print(f"  阻尼比: {damping_ratio}")
    
    # 创建shaper
    shaper = InputShaper(natural_freq, damping_ratio)
    
    # 获取各算法的脉冲序列
    zv_times, zv_amps = shaper.zv_shaping()
    zvd_times, zvd_amps = shaper.zvd_shaping()
    zvdd_times, zvdd_amps = shaper.zvdd_shaping()
    
    shapers = {
        'ZV': (zv_times, zv_amps),
        'ZVD': (zvd_times, zvd_amps),
        'ZVDD': (zvdd_times, zvdd_amps),
    }
    
    print("\n脉冲序列对比:")
    print("-"*80)
    for algo_name, (times, amps) in shapers.items():
        print(f"\n{algo_name} 算法:")
        print(f"  脉冲数: {len(times)}")
        print(f"  整形时间: {times[-1]:.6f}s")
        print(f"  脉冲幅值: {[f'{a:.6f}' for a in amps]}")
    print("-"*80)
    
    # 生成输入信号
    sampling_rate = 1000.0
    dt = 1.0 / sampling_rate
    duration = 1.0
    
    t_array = np.arange(int(duration * sampling_rate)) * dt
    input_signal = np.ones_like(t_array)
    
    print(f"\n仿真配置:")
    print(f"  采样率: {sampling_rate:.0f} Hz")
    print(f"  时长: {duration:.2f}s")
    
    # 创建虚拟系统用于metric计算
    from control.vibration_simulator import VibrationSystem
    system = VibrationSystem(natural_freq, damping_ratio)
    
    # 使用metric module的compare_algorithms函数
    print(f"\n计算性能指标...")
    metrics = compare_algorithms(shapers, system, input_signal, dt)
    
    print_metrics_table(metrics)
    
    # 保存详细结果
    print("\n详细结果:")
    for algo_name, algo_metrics in metrics.items():
        print(f"\n{algo_name}:")
        for key, value in algo_metrics.items():
            if isinstance(value, float):
                print(f"  {key}: {value:.6f}")
            else:
                print(f"  {key}: {value}")
    
    # 可视化脉冲序列对比
    print(f"\n生成可视化...")
    
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    colors = ['steelblue', 'darkorange', 'forestgreen']
    
    for ax, (algo_name, (times, amps)), color in zip(axes, shapers.items(), colors):
        ax.bar(range(len(times)), amps, width=0.6, alpha=0.7,
              color=color, edgecolor='black', linewidth=1.5)
        ax.set_xticks(range(len(times)))
        ax.set_xticklabels([f"{i+1}" for i in range(len(times))])
        ax.set_xlabel('脉冲编号', fontsize=11)
        ax.set_ylabel('脉冲幅值', fontsize=11)
        ax.set_title(f'{algo_name}\n脉冲数:{len(times)}, 时间:{times[-1]:.4f}s',
                    fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')
        ax.set_ylim([0, max(amps)*1.3])
    
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_02_impulse_comparison.png',
               dpi=150)
    print(f"  保存: outputs/example_02_impulse_comparison.png")
    plt.close()
    
    # 时间轴上的脉冲对比
    fig, ax = plt.subplots(figsize=(12, 6))
    
    y_offset = 0
    bar_height = 0.25
    colors_timeline = ['blue', 'red', 'green']
    
    for (algo_name, (times, amps)), color in zip(shapers.items(), colors_timeline):
        y_pos = y_offset + np.arange(len(times)) * bar_height * 0.1
        ax.bar(times, amps, width=0.001, bottom=y_offset, 
              alpha=0.7, color=color, label=algo_name, linewidth=1)
        y_offset += 1.2
    
    ax.set_xlabel('时间 (秒)', fontsize=12)
    ax.set_ylabel('脉冲幅值（按算法叠加）', fontsize=12)
    ax.set_title('脉冲序列时间轴对比', fontsize=13, fontweight='bold')
    ax.legend(fontsize=11, loc='upper right')
    ax.grid(True, alpha=0.3, axis='x')
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_02_impulse_timeline.png',
               dpi=150)
    print(f"  保存: outputs/example_02_impulse_timeline.png")
    plt.close()
    
    # 性能指标对比柱状图
    algo_names = list(metrics.keys())
    rv_values = [metrics[a]['residual_vibration'] for a in algo_names]
    duration_values = [metrics[a]['shaping_duration'] for a in algo_names]
    num_pulses = [metrics[a]['num_impulses'] for a in algo_names]
    
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    # 残余振动对比
    axes[0].bar(algo_names, rv_values, color=colors, alpha=0.7, edgecolor='black')
    axes[0].set_ylabel('残余振动幅值', fontsize=11)
    axes[0].set_title('残余振动对比\n(值越小越好)', fontsize=12, fontweight='bold')
    axes[0].grid(True, alpha=0.3, axis='y')
    for i, v in enumerate(rv_values):
        axes[0].text(i, v, f'{v:.6f}', ha='center', va='bottom', fontsize=10)
    
    # 整形时间对比
    axes[1].bar(algo_names, duration_values, color=colors, alpha=0.7, edgecolor='black')
    axes[1].set_ylabel('整形时间 (秒)', fontsize=11)
    axes[1].set_title('整形时间对比\n(值越小越快)', fontsize=12, fontweight='bold')
    axes[1].grid(True, alpha=0.3, axis='y')
    for i, v in enumerate(duration_values):
        axes[1].text(i, v, f'{v:.4f}', ha='center', va='bottom', fontsize=10)
    
    # 脉冲数对比
    axes[2].bar(algo_names, num_pulses, color=colors, alpha=0.7, edgecolor='black')
    axes[2].set_ylabel('脉冲数', fontsize=11)
    axes[2].set_title('脉冲数对比\n(值越小越简单)', fontsize=12, fontweight='bold')
    axes[2].grid(True, alpha=0.3, axis='y')
    for i, v in enumerate(num_pulses):
        axes[2].text(i, v, str(v), ha='center', va='bottom', fontsize=10)
    
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_02_metrics_comparison.png',
               dpi=150)
    print(f"  保存: outputs/example_02_metrics_comparison.png")
    plt.close()
    
    print("\n" + "="*80)
    print("示例2完成！")
    print("="*80)
    print("\n关键发现:")
    print("1. ZV最简单（2个脉冲），但振动抑制效果有限")
    print("2. ZVD中等复杂（3个脉冲），性能和复杂度的平衡")
    print("3. ZVDD最复杂（4个脉冲），整形效果最好")
    print("4. 整形时间随脉冲数增加而增加（ZVDD最长）")
    print("5. 对于低阻尼系统，ZVD通常是最好的选择")


if __name__ == '__main__':
    main()
