"""
示例3：鲁棒性分析

评估整形算法对频率参数误差的容错能力。

实际应用中，系统的自然频率可能因以下原因变化：
- 不同的打印头和喷嘴配置
- 加热导致的物理参数变化
- 机械磨损和松动
- 负载变化

这个示例演示在这些变化下，各算法的性能如何衰退。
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

try:
    from utils import setup_chinese_font
    setup_chinese_font()
except:
    pass


def test_algorithm_robustness(algorithm: str,
                             nominal_freq: float,
                             damping: float,
                             input_signal: np.ndarray,
                             dt: float,
                             freq_error_range: np.ndarray) -> dict:
    """
    测试单个算法的鲁棒性。
    
    参数：
        algorithm: 算法名 ('zv', 'zvd', 'zvdd')
        nominal_freq: 标称频率
        damping: 阻尼比
        input_signal: 输入信号
        dt: 时间步长
        freq_error_range: 频率误差列表（百分比）
    
    返回：
        残余振动列表
    """
    # 在标称频率下计算整形脉冲
    shaper = InputShaper(nominal_freq, damping)
    times, amps = shaper.get_impulse_sequence(algorithm)
    
    # 生成整形脉冲信号
    sampling_rate = 1.0 / dt
    shaper_signal = generate_impulse_train(
        times, amps,
        total_duration=times[-1] + 0.01,
        sampling_rate=sampling_rate
    )
    
    # 整形输入
    shaped_input = convolve_trajectory_with_shaper(
        input_signal, shaper_signal, mode='same'
    )
    
    # 测试不同的实际频率
    residual_vibrations = []
    
    for error_percent in freq_error_range:
        # 实际频率 = 标称频率 * (1 + 误差百分比)
        actual_freq = nominal_freq * (1 + error_percent / 100)
        
        # 创建实际系统
        actual_system = VibrationSystem(actual_freq, damping)
        
        # 仿真整形后的响应
        response = actual_system.simulate(shaped_input, dt)
        
        # 计算残余振动
        rv = residual_vibration(response['acceleration'])
        residual_vibrations.append(rv)
    
    return residual_vibrations


def main():
    print("="*80)
    print("示例3：整形算法鲁棒性分析")
    print("="*80)
    
    # 系统参数
    nominal_freq = 10.0
    damping_ratio = 0.05
    
    print(f"\n系统参数:")
    print(f"  标称自然频率: {nominal_freq:.2f} rad/s")
    print(f"  阻尼比: {damping_ratio}")
    
    # 生成输入信号
    sampling_rate = 1000.0
    dt = 1.0 / sampling_rate
    duration = 1.0
    
    t_array = np.arange(int(duration * sampling_rate)) * dt
    input_signal = np.ones_like(t_array)
    
    # 频率误差范围
    freq_errors = np.linspace(-30, 30, 13)  # -30% 到 +30%
    
    print(f"\n鲁棒性测试配置:")
    print(f"  频率误差范围: {freq_errors[0]:.0f}% 到 {freq_errors[-1]:.0f}%")
    print(f"  测试点数: {len(freq_errors)}")
    
    print(f"\n计算各算法的鲁棒性...")
    
    algorithms = ['zv', 'zvd', 'zvdd']
    results = {}
    
    for algo in algorithms:
        print(f"  计算 {algo.upper()} 算法...")
        vibrations = test_algorithm_robustness(
            algo, nominal_freq, damping_ratio,
            input_signal, dt, freq_errors
        )
        results[algo] = vibrations
    
    print(f"\n鲁棒性数据（残余振动）:")
    print("-"*80)
    print(f"{'频率误差(%)':<20}", end='')
    for algo in algorithms:
        print(f"{algo.upper():<20}", end='')
    print()
    print("-"*80)
    
    for i, error in enumerate(freq_errors):
        print(f"{error:>8.1f}%      ", end='')
        for algo in algorithms:
            print(f"{results[algo][i]:>18.6f}", end='')
        print()
    
    print("-"*80)
    
    # 绘制鲁棒性曲线
    print(f"\n生成可视化...")
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    colors = {'zv': 'blue', 'zvd': 'red', 'zvdd': 'green'}
    markers = {'zv': 'o', 'zvd': 's', 'zvdd': '^'}
    linestyles = {'zv': '-', 'zvd': '--', 'zvdd': '-.'}
    
    # 线性刻度
    ax = axes[0]
    for algo in algorithms:
        ax.plot(freq_errors, results[algo], 
               label=algo.upper(),
               color=colors[algo],
               marker=markers[algo],
               linestyle=linestyles[algo],
               linewidth=2,
               markersize=8)
    
    ax.axvline(x=0, color='gray', linestyle='--', linewidth=1, alpha=0.5,
              label='标称频率')
    ax.set_xlabel('频率误差 (%)', fontsize=12)
    ax.set_ylabel('残余振动幅值', fontsize=12)
    ax.set_title('鲁棒性分析 - 线性刻度', fontsize=13, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    
    # 对数刻度
    ax = axes[1]
    for algo in algorithms:
        vibrations = results[algo]
        # 避免log(0)
        vibrations_safe = np.maximum(vibrations, 1e-8)
        ax.semilogy(freq_errors, vibrations_safe,
                   label=algo.upper(),
                   color=colors[algo],
                   marker=markers[algo],
                   linestyle=linestyles[algo],
                   linewidth=2,
                   markersize=8)
    
    ax.axvline(x=0, color='gray', linestyle='--', linewidth=1, alpha=0.5,
              label='标称频率')
    ax.set_xlabel('频率误差 (%)', fontsize=12)
    ax.set_ylabel('残余振动幅值 (对数)', fontsize=12)
    ax.set_title('鲁棒性分析 - 对数刻度', fontsize=13, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3, which='both')
    
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_03_robustness.png',
               dpi=150)
    print(f"  保存: outputs/example_03_robustness.png")
    plt.close()
    
    # 计算并绘制性能衰退
    print(f"\n计算性能衰退指标...")
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # 以标称频率（0%误差）的性能为基准
    ref_idx = np.where(freq_errors == 0)[0][0]
    
    degradation = {}
    for algo in algorithms:
        ref_vibration = results[algo][ref_idx]
        degradation[algo] = []
        
        for vibration in results[algo]:
            # 性能衰退定义为相对增加的百分比
            if ref_vibration > 0:
                degrade_percent = (vibration - ref_vibration) / ref_vibration * 100
            else:
                degrade_percent = 0
            degradation[algo].append(degrade_percent)
    
    # 绘制衰退曲线
    for algo in algorithms:
        ax.plot(freq_errors, degradation[algo],
               label=algo.upper(),
               color=colors[algo],
               marker=markers[algo],
               linestyle=linestyles[algo],
               linewidth=2,
               markersize=8)
    
    ax.axhline(y=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
    ax.axvline(x=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
    ax.set_xlabel('频率误差 (%)', fontsize=12)
    ax.set_ylabel('性能衰退 (%)', fontsize=12)
    ax.set_title('整形性能衰退分析\n(相对于标称频率的衰退百分比)', 
                fontsize=13, fontweight='bold')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('/home/engine/project/outputs/example_03_degradation.png',
               dpi=150)
    print(f"  保存: outputs/example_03_degradation.png")
    plt.close()
    
    # 分析结论
    print("\n分析结论:")
    print("-"*80)
    
    # 找出±10%误差下性能最好的算法
    idx_10 = np.argmin(np.abs(freq_errors - 10))
    idx_minus10 = np.argmin(np.abs(freq_errors + 10))
    
    print("\n频率误差 ±10% 时的性能:")
    for algo in algorithms:
        avg_vibration = (results[algo][idx_10] + results[algo][idx_minus10]) / 2
        print(f"  {algo.upper()}: {avg_vibration:.6f}")
    
    # 找出±20%误差下性能最好的算法
    idx_20 = np.argmin(np.abs(freq_errors - 20))
    idx_minus20 = np.argmin(np.abs(freq_errors + 20))
    
    print("\n频率误差 ±20% 时的性能:")
    for algo in algorithms:
        avg_vibration = (results[algo][idx_20] + results[algo][idx_minus20]) / 2
        print(f"  {algo.upper()}: {avg_vibration:.6f}")
    
    print("\n" + "="*80)
    print("示例3完成！")
    print("="*80)
    print("\n关键发现:")
    print("1. ZV算法容错性最差，频率误差超过10%时性能下降明显")
    print("2. ZVD算法是容错性和性能的较好平衡")
    print("3. ZVDD算法在较大频率误差下仍保持良好性能")
    print("4. 在±10%频率误差范围内，各算法都有不同程度的性能衰退")
    print("5. 根据系统参数的确定性，选择合适的算法很关键")


if __name__ == '__main__':
    main()
