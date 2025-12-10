"""
Input Shaping 参数诊断工具

交互式工具，用于：
1. 输入机械系统参数（固有频率、阻尼比）
2. 自动计算最优脉冲序列
3. 绘制脉冲分布和预期效果
4. 对比不同整形算法

使用方法：
    python examples/diagnose_shaping_parameters.py
    
    # 或者指定参数直接运行
    python examples/diagnose_shaping_parameters.py --frequency 30 --damping 0.05
"""

import os
import sys
import argparse
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 导入项目模块
from utils.input_shaping import (
    ZVShaper, ZVDShaper, ZVDDShaper, EIShaper,
    MultiModeShaper,
    create_shaper,
    calculate_shaping_parameters,
    compare_shapers,
    get_available_shapers
)
from utils.signal_shaper import InputShaper
from utils.vibration_dynamics import VibrationSystem, compute_vibration_metrics

# 尝试配置中文字体
try:
    from utils.plot_config import setup_chinese_font
    setup_chinese_font()
except Exception:
    pass


def print_header(title: str) -> None:
    """打印标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def print_subheader(title: str) -> None:
    """打印子标题"""
    print(f"\n--- {title} ---")


def get_user_input_float(prompt: str, default: float, min_val: float = None, max_val: float = None) -> float:
    """
    获取用户输入的浮点数
    
    参数:
        prompt: 提示信息
        default: 默认值
        min_val: 最小值限制
        max_val: 最大值限制
        
    返回:
        用户输入的浮点数
    """
    while True:
        try:
            user_input = input(f"{prompt} [{default}]: ").strip()
            if not user_input:
                value = default
            else:
                value = float(user_input)
            
            if min_val is not None and value < min_val:
                print(f"  错误: 值必须 >= {min_val}")
                continue
            if max_val is not None and value > max_val:
                print(f"  错误: 值必须 <= {max_val}")
                continue
            
            return value
        except ValueError:
            print("  错误: 请输入有效的数字")


def get_user_input_choice(prompt: str, choices: list, default: int = 0) -> int:
    """
    获取用户选择
    
    参数:
        prompt: 提示信息
        choices: 选项列表
        default: 默认选项索引
        
    返回:
        选择的索引
    """
    print(prompt)
    for i, choice in enumerate(choices):
        marker = "*" if i == default else " "
        print(f"  {marker} {i+1}. {choice}")
    
    while True:
        try:
            user_input = input(f"选择 [1-{len(choices)}, 默认{default+1}]: ").strip()
            if not user_input:
                return default
            
            idx = int(user_input) - 1
            if 0 <= idx < len(choices):
                return idx
            print(f"  错误: 请选择 1-{len(choices)}")
        except ValueError:
            print("  错误: 请输入数字")


def diagnose_single_frequency(fn: float, zeta: float, output_dir: Path = None):
    """
    单频率系统诊断
    
    参数:
        fn: 固有频率 (Hz)
        zeta: 阻尼比
        output_dir: 输出目录
    """
    print_header(f"单频率系统诊断: fn={fn}Hz, zeta={zeta}")
    
    # 计算基本参数
    params = calculate_shaping_parameters(fn, zeta)
    
    print_subheader("系统参数")
    print(f"  固有频率 (fn):     {params['natural_frequency']:.2f} Hz")
    print(f"  阻尼比 (zeta):     {params['damping_ratio']:.4f}")
    print(f"  无阻尼角频率:      {params['omega_n']:.2f} rad/s")
    print(f"  阻尼角频率:        {params['omega_d']:.2f} rad/s")
    print(f"  阻尼周期 (T_d):    {params['T_d']*1000:.3f} ms")
    print(f"  衰减因子 (K):      {params['K']:.6f}")
    
    # 创建整形器
    shapers = {
        'ZV': ZVShaper(fn, zeta),
        'ZVD': ZVDShaper(fn, zeta),
        'ZVDD': ZVDDShaper(fn, zeta)
    }
    
    # 打印脉冲参数
    print_subheader("整形器脉冲参数")
    for name, shaper in shapers.items():
        times = shaper.get_pulse_times()
        amps = shaper.get_pulse_amplitudes()
        duration = shaper.get_total_duration()
        
        print(f"\n  {name} 整形器:")
        print(f"    脉冲数:     {len(times)}")
        print(f"    总延迟:     {duration*1000:.3f} ms")
        print(f"    脉冲序列:")
        for i, (t, a) in enumerate(zip(times, amps)):
            print(f"      脉冲{i+1}: t={t*1000:8.4f}ms, A={a:.6f}")
        print(f"    幅度和:     {sum(amps):.10f}")
    
    # 仿真对比
    print_subheader("振动抑制效果仿真")
    
    system = VibrationSystem(fn, zeta)
    dt = 0.0001
    t_final = max(0.2, 5 / fn)  # 至少5个周期
    time = np.arange(0, t_final, dt)
    
    results = {}
    
    # 无整形
    input_unshaped = np.ones_like(time)
    pos_unshaped, _, _ = system.simulate_motion(time, input_unshaped)
    metrics_unshaped = compute_vibration_metrics(time, pos_unshaped, 1.0)
    results['无整形'] = {
        'position': pos_unshaped,
        'metrics': metrics_unshaped
    }
    
    # 各整形方法
    for name, shaper in shapers.items():
        input_shaper = InputShaper(shaper)
        _, shaped_step = input_shaper.shape_step_command(1.0, dt, t_final)
        
        input_shaped = np.zeros_like(time)
        input_shaped[:min(len(shaped_step), len(time))] = shaped_step[:min(len(shaped_step), len(time))]
        
        pos_shaped, _, _ = system.simulate_motion(time, input_shaped)
        metrics = compute_vibration_metrics(time, pos_shaped, 1.0)
        
        results[name] = {
            'position': pos_shaped,
            'metrics': metrics
        }
    
    # 打印结果
    print(f"\n  {'方法':<10} {'峰值振动':<12} {'超调(%)':<12} {'稳定时间(ms)':<15} {'振动抑制(%)':<12}")
    print("  " + "-" * 65)
    
    peak_unshaped = results['无整形']['metrics']['peak_vibration']
    for name in ['无整形', 'ZV', 'ZVD', 'ZVDD']:
        m = results[name]['metrics']
        suppression = (peak_unshaped - m['peak_vibration']) / peak_unshaped * 100 if name != '无整形' else 0
        print(f"  {name:<10} {m['peak_vibration']:<12.6f} {m['overshoot_percent']:<12.2f} "
              f"{m['settling_time']*1000:<15.2f} {suppression:<12.1f}")
    
    # 绘图
    if output_dir:
        fig, axes = plt.subplots(2, 2, figsize=(12, 9))
        fig.suptitle(f'Input Shaping参数诊断: fn={fn}Hz, ζ={zeta}', fontsize=14, fontweight='bold')
        
        colors = {'无整形': 'red', 'ZV': 'blue', 'ZVD': 'green', 'ZVDD': 'purple'}
        
        # 子图1: 脉冲序列
        ax1 = axes[0, 0]
        y_offset = 0
        for name, shaper in shapers.items():
            times_ms = shaper.get_pulse_times() * 1000
            amps = shaper.get_pulse_amplitudes()
            markerline, stemlines, baseline = ax1.stem(
                times_ms, amps + y_offset, linefmt='-', markerfmt='o', basefmt=' ', label=name
            )
            plt.setp(markerline, color=colors[name])
            plt.setp(stemlines, color=colors[name])
            y_offset += 0.02
        ax1.set_xlabel('时间 (ms)')
        ax1.set_ylabel('脉冲幅度')
        ax1.set_title('整形器脉冲序列')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 子图2: 位置响应
        ax2 = axes[0, 1]
        for name, data in results.items():
            ax2.plot(time*1000, data['position'], color=colors[name], 
                    linewidth=1.5, label=name)
        ax2.axhline(y=1.0, color='black', linestyle='--', linewidth=0.8)
        ax2.set_xlabel('时间 (ms)')
        ax2.set_ylabel('位置')
        ax2.set_title('阶跃响应对比')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        ax2.set_xlim([0, min(200, t_final*1000)])
        
        # 子图3: 灵敏度曲线
        ax3 = axes[1, 0]
        freq_range = (fn * 0.5, fn * 1.5)
        for name, shaper in shapers.items():
            freqs, sensitivity = shaper.get_sensitivity_curve(freq_range, 200)
            ax3.plot(freqs, sensitivity, color=colors[name], linewidth=2, label=name)
        ax3.axvline(x=fn, color='black', linestyle='--', linewidth=0.8, label=f'fn={fn}Hz')
        ax3.set_xlabel('频率 (Hz)')
        ax3.set_ylabel('灵敏度')
        ax3.set_title('灵敏度曲线')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 子图4: 性能对比
        ax4 = axes[1, 1]
        names = ['ZV', 'ZVD', 'ZVDD']
        x = np.arange(len(names))
        width = 0.35
        
        # 峰值振动
        peak_values = [results[n]['metrics']['peak_vibration'] * 100 for n in names]
        # 延迟时间
        delay_values = [shapers[n].get_total_duration() * 1000 for n in names]
        
        ax4_twin = ax4.twinx()
        bars1 = ax4.bar(x - width/2, peak_values, width, label='残余振动(%)', color='steelblue')
        bars2 = ax4_twin.bar(x + width/2, delay_values, width, label='延迟时间(ms)', color='coral')
        
        ax4.set_xlabel('整形算法')
        ax4.set_ylabel('残余振动 (%)', color='steelblue')
        ax4_twin.set_ylabel('延迟时间 (ms)', color='coral')
        ax4.set_xticks(x)
        ax4.set_xticklabels(names)
        ax4.set_title('性能对比')
        
        # 合并图例
        lines1, labels1 = ax4.get_legend_handles_labels()
        lines2, labels2 = ax4_twin.get_legend_handles_labels()
        ax4.legend(lines1 + lines2, labels1 + labels2, loc='upper right')
        
        plt.tight_layout()
        
        output_file = output_dir / f'diagnosis_fn{fn:.0f}_zeta{zeta:.3f}.png'
        fig.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"\n  图像已保存: {output_file}")
        
        plt.close(fig)


def diagnose_multi_frequency(frequencies: list, damping_ratios: list, output_dir: Path = None):
    """
    多频率系统诊断
    
    参数:
        frequencies: 频率列表
        damping_ratios: 阻尼比列表
        output_dir: 输出目录
    """
    print_header("多频率系统诊断")
    
    print_subheader("系统参数")
    for i, (fn, zeta) in enumerate(zip(frequencies, damping_ratios)):
        print(f"  模态{i+1}: fn={fn:.2f}Hz, zeta={zeta:.4f}")
    
    # 创建整形器
    single_shapers = {
        f'单模态ZV(fn1={frequencies[0]}Hz)': ZVShaper(frequencies[0], damping_ratios[0]),
        f'单模态ZVD(fn1={frequencies[0]}Hz)': ZVDShaper(frequencies[0], damping_ratios[0])
    }
    
    multi_shapers = {
        '多模态ZV': MultiModeShaper(frequencies, damping_ratios, 'ZV'),
        '多模态ZVD': MultiModeShaper(frequencies, damping_ratios, 'ZVD')
    }
    
    all_shapers = {**single_shapers, **multi_shapers}
    
    # 打印脉冲参数
    print_subheader("整形器脉冲参数")
    for name, shaper in all_shapers.items():
        times = shaper.get_pulse_times()
        amps = shaper.get_pulse_amplitudes()
        duration = shaper.get_total_duration()
        
        print(f"\n  {name}:")
        print(f"    脉冲数:     {len(times)}")
        print(f"    总延迟:     {duration*1000:.3f} ms")
        print(f"    幅度和:     {sum(amps):.10f}")
    
    # 多模态系统仿真
    from utils.vibration_dynamics import MultiModeVibrationSystem
    
    system = MultiModeVibrationSystem(frequencies, damping_ratios)
    
    dt = 0.0001
    t_final = max(0.3, 5 / min(frequencies))
    time = np.arange(0, t_final, dt)
    
    results = {}
    
    # 无整形
    input_unshaped = np.ones_like(time)
    pos_unshaped, _, _ = system.simulate_motion(time, input_unshaped)
    metrics_unshaped = compute_vibration_metrics(time, pos_unshaped, 1.0)
    results['无整形'] = {
        'position': pos_unshaped,
        'metrics': metrics_unshaped
    }
    
    # 各整形方法
    for name, shaper in all_shapers.items():
        input_shaper = InputShaper(shaper)
        _, shaped_step = input_shaper.shape_step_command(1.0, dt, t_final)
        
        input_shaped = np.zeros_like(time)
        input_shaped[:min(len(shaped_step), len(time))] = shaped_step[:min(len(shaped_step), len(time))]
        
        pos_shaped, _, _ = system.simulate_motion(time, input_shaped)
        metrics = compute_vibration_metrics(time, pos_shaped, 1.0)
        
        results[name] = {
            'position': pos_shaped,
            'metrics': metrics
        }
    
    # 打印结果
    print_subheader("振动抑制效果")
    print(f"\n  {'方法':<30} {'峰值振动':<12} {'振动抑制(%)':<12}")
    print("  " + "-" * 55)
    
    peak_unshaped = results['无整形']['metrics']['peak_vibration']
    for name in results.keys():
        m = results[name]['metrics']
        suppression = (peak_unshaped - m['peak_vibration']) / peak_unshaped * 100 if name != '无整形' else 0
        print(f"  {name:<30} {m['peak_vibration']:<12.6f} {suppression:<12.1f}")
    
    # 绘图
    if output_dir:
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        freq_str = "_".join([f"{f:.0f}" for f in frequencies])
        fig.suptitle(f'多频率系统诊断: {frequencies}Hz', fontsize=14, fontweight='bold')
        
        colors = {
            '无整形': 'red',
            list(single_shapers.keys())[0]: 'blue',
            list(single_shapers.keys())[1]: 'cyan',
            '多模态ZV': 'green',
            '多模态ZVD': 'purple'
        }
        
        # 子图1: 位置响应
        ax1 = axes[0, 0]
        for name, data in results.items():
            ax1.plot(time*1000, data['position'], color=colors.get(name, 'gray'), 
                    linewidth=1.2, label=name[:20])
        ax1.axhline(y=1.0, color='black', linestyle='--', linewidth=0.8)
        ax1.set_xlabel('时间 (ms)')
        ax1.set_ylabel('位置')
        ax1.set_title('阶跃响应对比')
        ax1.legend(loc='lower right', fontsize=8)
        ax1.grid(True, alpha=0.3)
        
        # 子图2: 残余振动
        ax2 = axes[0, 1]
        for name, data in results.items():
            residual = data['position'] - 1.0
            ax2.plot(time*1000, residual, color=colors.get(name, 'gray'), 
                    linewidth=1.2, label=name[:20])
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax2.set_xlabel('时间 (ms)')
        ax2.set_ylabel('残余振动')
        ax2.set_title('残余振动对比')
        ax2.legend(loc='upper right', fontsize=8)
        ax2.grid(True, alpha=0.3)
        
        # 子图3: FFT频谱
        ax3 = axes[1, 0]
        for name, data in results.items():
            residual = data['position'] - 1.0
            n = len(residual)
            fft_result = np.fft.fft(residual)
            freqs = np.fft.fftfreq(n, dt)
            positive_mask = freqs > 0
            freqs = freqs[positive_mask]
            magnitude = np.abs(fft_result[positive_mask]) * 2 / n
            
            freq_mask = freqs <= max(frequencies) * 2
            ax3.semilogy(freqs[freq_mask], magnitude[freq_mask] + 1e-10, 
                        color=colors.get(name, 'gray'), linewidth=1.2, label=name[:20])
        
        for fn in frequencies:
            ax3.axvline(x=fn, color='gray', linestyle='--', linewidth=0.8, alpha=0.5)
        ax3.set_xlabel('频率 (Hz)')
        ax3.set_ylabel('幅度 (对数)')
        ax3.set_title('FFT频谱')
        ax3.legend(loc='upper right', fontsize=8)
        ax3.grid(True, alpha=0.3)
        
        # 子图4: 灵敏度曲线
        ax4 = axes[1, 1]
        freq_range = (min(frequencies) * 0.5, max(frequencies) * 1.5)
        
        for name, shaper in multi_shapers.items():
            freqs, sensitivity = shaper.get_sensitivity_curve(freq_range, 200)
            ax4.plot(freqs, sensitivity, color=colors.get(name, 'gray'), 
                    linewidth=2, label=name)
        
        for fn in frequencies:
            ax4.axvline(x=fn, color='gray', linestyle='--', linewidth=0.8, alpha=0.5)
        ax4.set_xlabel('频率 (Hz)')
        ax4.set_ylabel('灵敏度')
        ax4.set_title('多模态整形器灵敏度曲线')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        output_file = output_dir / f'diagnosis_multimode_{freq_str}.png'
        fig.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"\n  图像已保存: {output_file}")
        
        plt.close(fig)


def interactive_mode():
    """
    交互模式主函数
    """
    print_header("Input Shaping 参数诊断工具")
    print("\n本工具帮助您为机械系统选择最优的Input Shaping参数。")
    
    # 选择模式
    mode = get_user_input_choice(
        "\n选择诊断模式:",
        ["单频率系统 (一个共振频率)", "多频率系统 (多个共振频率)"],
        default=0
    )
    
    # 创建输出目录
    output_dir = project_root / "outputs"
    output_dir.mkdir(exist_ok=True)
    
    if mode == 0:
        # 单频率模式
        print_subheader("输入系统参数")
        fn = get_user_input_float("固有频率 (Hz)", 30.0, min_val=0.1)
        zeta = get_user_input_float("阻尼比", 0.05, min_val=0.0, max_val=0.99)
        
        diagnose_single_frequency(fn, zeta, output_dir)
        
    else:
        # 多频率模式
        print_subheader("输入系统参数")
        
        num_modes = int(get_user_input_float("模态数量", 2.0, min_val=2, max_val=5))
        
        frequencies = []
        damping_ratios = []
        
        for i in range(num_modes):
            print(f"\n  模态 {i+1}:")
            fn = get_user_input_float(f"    固有频率 (Hz)", 30.0 + i*20, min_val=0.1)
            zeta = get_user_input_float(f"    阻尼比", 0.05, min_val=0.0, max_val=0.99)
            frequencies.append(fn)
            damping_ratios.append(zeta)
        
        diagnose_multi_frequency(frequencies, damping_ratios, output_dir)
    
    # 询问是否继续
    print("\n" + "=" * 60)
    continue_choice = input("是否继续诊断其他参数? (y/n) [n]: ").strip().lower()
    if continue_choice == 'y':
        interactive_mode()


def batch_mode(args):
    """
    批处理模式
    
    参数:
        args: 命令行参数
    """
    # 创建输出目录
    output_dir = project_root / "outputs"
    output_dir.mkdir(exist_ok=True)
    
    if args.frequencies:
        # 多频率模式
        frequencies = [float(f) for f in args.frequencies.split(',')]
        if args.damping:
            damping_ratios = [float(d) for d in args.damping.split(',')]
            if len(damping_ratios) != len(frequencies):
                damping_ratios = [damping_ratios[0]] * len(frequencies)
        else:
            damping_ratios = [0.05] * len(frequencies)
        
        diagnose_multi_frequency(frequencies, damping_ratios, output_dir)
    else:
        # 单频率模式
        fn = args.frequency if args.frequency else 30.0
        zeta = args.damping if args.damping else 0.05
        
        diagnose_single_frequency(fn, zeta, output_dir)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Input Shaping 参数诊断工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 交互模式
  python diagnose_shaping_parameters.py
  
  # 单频率模式
  python diagnose_shaping_parameters.py --frequency 30 --damping 0.05
  
  # 多频率模式
  python diagnose_shaping_parameters.py --frequencies "30,50" --damping "0.05,0.03"
        """
    )
    
    parser.add_argument('-f', '--frequency', type=float, 
                       help='固有频率 (Hz)')
    parser.add_argument('-d', '--damping', type=float, default=0.05,
                       help='阻尼比 (默认: 0.05)')
    parser.add_argument('--frequencies', type=str,
                       help='多个频率，逗号分隔 (例如: "30,50")')
    parser.add_argument('-i', '--interactive', action='store_true',
                       help='强制交互模式')
    
    args = parser.parse_args()
    
    # 决定运行模式
    if args.interactive or (args.frequency is None and args.frequencies is None):
        interactive_mode()
    else:
        batch_mode(args)
    
    print("\n诊断完成！")


if __name__ == '__main__':
    main()
