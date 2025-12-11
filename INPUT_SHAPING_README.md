# Input Shaping 振动抑制算法库

这是一个完整的Python实现，用于3D打印机和其他机械系统的振动抑制。

## 快速开始

### 1. 环境设置

```bash
# 安装依赖
pip install --break-system-packages numpy scipy matplotlib pytest

# 设置Python路径
export PYTHONPATH=/home/engine/project:$PYTHONPATH
```

### 2. 运行演示

```bash
# 快速演示
python quick_demo.py

# 完整示例
python examples/example_01_basic_zv.py
python examples/example_02_algorithm_comparison.py
python examples/example_03_robustness_analysis.py
python examples/example_04_3d_printer_simulation.py
python examples/example_05_fft_analysis.py
```

### 3. 运行测试

```bash
PYTHONPATH=/home/engine/project python -m pytest tests/test_input_shaping.py -v
```

## 模块结构

```
control/
├── input_shaping.py       # 核心算法（ZV、ZVD、ZVDD、EI）
├── signal_processing.py   # 信号处理
├── vibration_simulator.py # 系统仿真
├── vibration_metrics.py   # 性能指标
└── visualization.py       # 可视化工具
```

## 基本使用

### 创建整形器

```python
from control.input_shaping import InputShaper

# 创建整形器
shaper = InputShaper(
    natural_frequency=10.0,  # rad/s
    damping_ratio=0.05
)

# 获取脉冲序列
times, amps = shaper.zvd_shaping()
print(f"脉冲数: {len(times)}")
print(f"整形时间: {times[-1]:.4f}s")
```

### 系统仿真

```python
from control.vibration_simulator import VibrationSystem
import numpy as np

# 创建系统
system = VibrationSystem(natural_frequency=10.0, damping_ratio=0.05)

# 生成输入信号
input_signal = np.ones(1000)

# 仿真
response = system.simulate(input_signal, dt=0.001)

# 获取结果
position = response['position']
velocity = response['velocity']
acceleration = response['acceleration']
```

### 性能评估

```python
from control.vibration_metrics import residual_vibration

# 计算残余振动
rv = residual_vibration(response['acceleration'])
print(f"残余振动: {rv:.6f}")
```

## 支持的算法

| 算法 | 脉冲数 | 特点 |
|------|--------|------|
| ZV   | 2      | 最简单，容错性差 |
| ZVD  | 3      | **推荐使用**，性能好 |
| ZVDD | 4      | 最鲁棒，容错性最好 |
| EI   | 4      | 参数化，高度可定制 |

## 关键特性

✅ **多种算法支持**：ZV、ZVD、ZVDD、EI脉冲整形
✅ **完整的系统仿真**：基于二阶ODE的精确物理模型
✅ **丰富的性能指标**：残余振动、超调量、稳定时间、频率响应等
✅ **可视化工具**：频谱分析、响应对比、鲁棒性分析
✅ **详细的文档**：所有代码都有中文注释
✅ **完整的测试**：35个单元测试，覆盖所有关键功能

## 实际应用

### 3D打印机

Input Shaping可以消除打印件中的"鬼影"（ghosting），提高打印清晰度：

```python
from control.input_shaping import InputShaper
from control.signal_processing import create_trapezoidal_trajectory

# 打印头运动参数
shaper = InputShaper(natural_frequency=10.0, damping_ratio=0.05)
times, amps = shaper.zvd_shaping()

# 生成梯形速度轨迹
velocity_profile, duration = create_trapezoidal_trajectory(
    max_velocity=100.0,  # mm/s
    acceleration=50.0,   # mm/s²
    distance=100.0,      # mm
    sampling_rate=1000.0 # Hz
)

# 应用整形...
```

## 学习路径

1. **基础概念**：阅读 `example_01_basic_zv.py`
2. **算法对比**：运行 `example_02_algorithm_comparison.py`
3. **鲁棒性分析**：研究 `example_03_robustness_analysis.py`
4. **实际应用**：查看 `example_04_3d_printer_simulation.py`
5. **深入理解**：学习 `example_05_fft_analysis.py`

## 性能示例

在典型的3D打印机参数下（ωn=10rad/s, ζ=0.05）：

- **未整形加速度残余振动**: 0.8324
- **ZVD整形后残余振动**: 0.4932
- **振动抑制比**: **40.75%**

## 数学基础

### 二阶系统

传递函数：
$$G(s) = \frac{\omega_n^2}{s^2 + 2\zeta\omega_n s + \omega_n^2}$$

脉冲响应：
$$h(t) = \frac{\omega_n}{\omega_d} e^{-\zeta\omega_n t} \sin(\omega_d t)$$

其中：
- $\omega_n$ = 自然频率 (rad/s)
- $\zeta$ = 阻尼比
- $\omega_d = \omega_n\sqrt{1-\zeta^2}$ = 阻尼振动频率

### ZVD脉冲参数

脉冲间隔：$T = \pi / \omega_d$ （一个半周期）

衰减系数：$K = e^{-\zeta\omega_n T}$

脉冲幅值：
- $A_1 = 1 / (1 + 2K + K^2)$
- $A_2 = 2K / (1 + 2K + K^2)$
- $A_3 = K^2 / (1 + 2K + K^2)$

## 故障排除

### 导入错误

```bash
export PYTHONPATH=/home/engine/project:$PYTHONPATH
```

### 缺少依赖

```bash
pip install --break-system-packages numpy scipy matplotlib pytest
```

### 测试失败

确保PYTHONPATH正确设置，然后运行：
```bash
PYTHONPATH=/home/engine/project python -m pytest tests/test_input_shaping.py -v
```

## 参考文献

- Singer, N. C., & Seering, W. P. (1990). Preshaping command inputs to reduce system vibration. Journal of dynamic systems, measurement, and control, 112(1), 76-82.
- Singhose, W. (2007). Command shaping for flexible systems: A review of the first 50 years. International Journal of Precision Engineering and Manufacturing, 8(4), 141-150.

## 许可证

MIT License

## 联系方式

如有问题或建议，欢迎提出Issue或Pull Request。
