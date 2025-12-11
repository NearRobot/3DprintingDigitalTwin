"""
控制模块

提供各类控制算法实现，包括 Input Shaping、PID、LQR、MPC 等。

主要模块：
- input_shaping: Input Shaping振动抑制算法（ZV、ZVD、ZVDD、EI）
- signal_processing: 信号处理（脉冲生成、轨迹卷积、频谱分析）
- vibration_simulator: 振动系统仿真
- vibration_metrics: 性能评估指标
- visualization: 可视化工具
"""

from .input_shaping import InputShaper, validate_impulse_sequence
from .signal_processing import (
    generate_impulse_train,
    get_system_impulse_response,
    convolve_trajectory_with_shaper,
    create_trapezoidal_trajectory,
    create_step_input,
    apply_filter,
)
from .vibration_simulator import (
    VibrationSystem,
    simulate_system_response,
    compare_with_without_shaping,
)
from .vibration_metrics import (
    residual_vibration,
    residual_vibration_rms,
    peak_overshoot,
    settling_time,
    frequency_spectrum,
    dominant_frequency,
    vibration_reduction_ratio,
    robustness_to_frequency_error,
    compare_algorithms,
    print_metrics_table,
)
from .visualization import (
    plot_impulse_sequences,
    plot_system_response_comparison,
    plot_frequency_spectrum_comparison,
    plot_robustness_analysis,
    plot_algorithm_comparison_table,
    plot_trajectory_deformation,
    plot_input_and_output,
)

__all__ = [
    'InputShaper',
    'validate_impulse_sequence',
    'generate_impulse_train',
    'get_system_impulse_response',
    'convolve_trajectory_with_shaper',
    'create_trapezoidal_trajectory',
    'create_step_input',
    'apply_filter',
    'VibrationSystem',
    'simulate_system_response',
    'compare_with_without_shaping',
    'residual_vibration',
    'residual_vibration_rms',
    'peak_overshoot',
    'settling_time',
    'frequency_spectrum',
    'dominant_frequency',
    'vibration_reduction_ratio',
    'robustness_to_frequency_error',
    'compare_algorithms',
    'print_metrics_table',
    'plot_impulse_sequences',
    'plot_system_response_comparison',
    'plot_frequency_spectrum_comparison',
    'plot_robustness_analysis',
    'plot_algorithm_comparison_table',
    'plot_trajectory_deformation',
    'plot_input_and_output',
]
