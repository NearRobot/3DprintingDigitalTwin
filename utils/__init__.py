"""
工具模块包

提供绘图、配置、Input Shaping和其他通用工具函数。
包含完整的Matplotlib中文字体解决方案和振动控制算法。
"""

from . import plot_config
from .plot_config import (
    setup_chinese_font,
    detect_chinese_font,
    get_available_fonts,
    reset_font_config,
    get_font_config_info,
    list_available_chinese_fonts,
    complete_chinese_font_setup,
    diagnose_chinese_display,
    quick_fix_chinese_display,
)

# 导入字体安装和缓存清理模块
try:
    from . import font_installer
    from .font_installer import FontInstaller
    from . import clear_matplotlib_cache
    from .clear_matplotlib_cache import MatplotlibCacheCleaner
    
    _FONT_INSTALLER_AVAILABLE = True
except ImportError:
    _FONT_INSTALLER_AVAILABLE = False
    FontInstaller = None
    MatplotlibCacheCleaner = None

# 导入Input Shaping模块
try:
    from . import input_shaping
    from .input_shaping import (
        ZVShaper,
        ZVDShaper,
        ZVDDShaper,
        EIShaper,
        MultiModeShaper,
        create_shaper,
        create_multimode_shaper,
        calculate_shaping_parameters,
        compare_shapers,
        get_available_shapers,
    )
    
    from . import signal_shaper
    from .signal_shaper import (
        InputShaper,
        TrajectoryGenerator,
        shape_trajectory,
        compare_shaping_methods,
    )
    
    from . import vibration_dynamics
    from .vibration_dynamics import (
        VibrationSystem,
        MultiModeVibrationSystem,
        create_vibration_system,
        create_multimode_system,
        compute_vibration_metrics,
    )
    
    _INPUT_SHAPING_AVAILABLE = True
except ImportError:
    _INPUT_SHAPING_AVAILABLE = False
    # 设置占位符
    input_shaping = None
    signal_shaper = None
    vibration_dynamics = None
    ZVShaper = None
    ZVDShaper = None
    ZVDDShaper = None
    EIShaper = None
    MultiModeShaper = None
    create_shaper = None
    create_multimode_shaper = None
    calculate_shaping_parameters = None
    compare_shapers = None
    get_available_shapers = None
    InputShaper = None
    TrajectoryGenerator = None
    shape_trajectory = None
    compare_shaping_methods = None
    VibrationSystem = None
    MultiModeVibrationSystem = None
    create_vibration_system = None
    create_multimode_system = None
    compute_vibration_metrics = None

__all__ = [
    # 绘图配置
    "plot_config",
    "setup_chinese_font",
    "detect_chinese_font",
    "get_available_fonts",
    "reset_font_config",
    "get_font_config_info",
    "list_available_chinese_fonts",
    "complete_chinese_font_setup",
    "diagnose_chinese_display",
    "quick_fix_chinese_display",
    # 字体安装和缓存
    "font_installer",
    "clear_matplotlib_cache",
    "FontInstaller",
    "MatplotlibCacheCleaner",
    "_FONT_INSTALLER_AVAILABLE",
    # Input Shaping算法
    "input_shaping",
    "ZVShaper",
    "ZVDShaper",
    "ZVDDShaper",
    "EIShaper",
    "MultiModeShaper",
    "create_shaper",
    "create_multimode_shaper",
    "calculate_shaping_parameters",
    "compare_shapers",
    "get_available_shapers",
    # 信号整形
    "signal_shaper",
    "InputShaper",
    "TrajectoryGenerator",
    "shape_trajectory",
    "compare_shaping_methods",
    # 振动动力学
    "vibration_dynamics",
    "VibrationSystem",
    "MultiModeVibrationSystem",
    "create_vibration_system",
    "create_multimode_system",
    "compute_vibration_metrics",
    "_INPUT_SHAPING_AVAILABLE",
]
