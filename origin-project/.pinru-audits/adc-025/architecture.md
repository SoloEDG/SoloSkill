# 职责与验证
lexer→namespaces→structure→matching（依赖query编译）→retention→results。Engine只有编排职责。
命名空间声明改变当前元素/属性展开名，改变路径匹配和候选接纳；候选接纳决定真实子树保留；祖先候选闭合决定晚结果是否可见；错误导致内部待定队列失效。没有把多个独立功能并排冒称跨模块整合。全部模块由tests/test_stream.py和logs/check.log端到端执行。
冻结15个文件，题面独立哈希，源文件未加入答案。识别出的任意切分失败前缀差异不偷偷修成答案，单列Bug。模块数量不能替代逐题困难/P6结论。
