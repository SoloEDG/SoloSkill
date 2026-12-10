# 高斯后验学习台

Python 3.9+标准库与C++20 CPU工程。正定先验与高斯观测形成后验，提供均值、联合协方差及预测方差。默认先验为单位精度、零自然参数。数据为自行生成的数值观测。

运行make check后，python3 gaussian.py fit observations.ndjson --chunk 1 --save model.json拟合。--prior model.json从既有后验继续接纳新观测。predict输入JSON含model、x及可选noise_precision。观测每行含id、x、y、precision，后者为正噪声精度。每条完整记录须换行结束。

先验只合并一次，重复身份在单批内拒绝。跨批调用由调用方保证观测集合互不重叠。当前仅独立标量观测噪声和稠密正定参数状态。非法、非正定及不可表示状态拒绝发布。
