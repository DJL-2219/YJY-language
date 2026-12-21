---
name: yjy
description: 编写、调试或审查本项目 YJY v0.1 的 .yjy 脚本，设计语言黑盒用例，排查解释器报错或共享状态问题时使用。仅修改 Python GUI 或制作演示材料时无需使用。
---

# 开发 YJY 脚本

在包含 yjy.py、yjy_parser.py、tests 的项目根目录执行命令。先读根目录 AGENTS.md，确认改动范围。此文件可直接作为项目指令读取，无需全局安装。

## 确定输入和输出

写出逐行输入、预期标准输出和失败条件。用[规格](../../../YJY语言规格.md)核对语法，按需查[解析器](../../../yjy_parser.py)的词法与优先级、[解释器](../../../yjy.py)的求值与内置函数。若实际行为与规格不一致，给出最小复现并说明差异。

## 实现约束

- UTF-8，# 行注释，ASCII 标识符，双引号字符串，简单语句以分号结束。用 let 声明，再用 = 更新。保留内置名。不要生成 import、for、break、浮点数、切片、异常捕获或 Python 方法调用。
- 仅用 read()、int(s)、len(x)、push(a,x)、print(x) 五个内置函数。read 每次取一行，EOF 报错。int 仅接受可带负号的十进制数字串。print 一次一个标量。不要直接打印容器或把字符串和数字相加。
- 整除 / 向零截断。条件必须是布尔值，使用 true、false、!、&&、||。利用短路先查边界再读下标。用 if/else、while 和 each a -> x { ... }。each 仅接受数组，进入时浅复制引用序列，每轮新建绑定。
- 数组从零索引，写入已有位置或用 push 追加。结构字段固定。赋值、传参共享容器，== 检查容器身份。需要历史状态时复制可能被修改的层，参考[坐标示例](../../examples/snapshot.yjy)和[推箱子](../../../sokoban.yjy)的 tryMove。
- 函数写在顶层，如 `fn inc(x) { return x + 1; }`。允许递归和前向调用。参数按位置绑定，可见已声明的全局变量，不能读取调用者局部变量。省略 return 得 false。局部 let 可遮蔽外层变量，赋值更新最近绑定。

## 验证与交付

先用 PowerShell 跑通[输入示例](../../examples/total.yjy)，再将路径和数据换成目标程序。首条应输出 10，第二条依次输出 9 和 2。

~~~powershell
3,7,-2,5 | python -B yjy.py 成果页/examples/total.yjy
python -B yjy.py 成果页/examples/snapshot.yjy
~~~

分别测正常输入、空或最小规模和预期失败。逐行比较 stdout，检查 stderr 与 $LASTEXITCODE。成功应为 0 且无诊断，语言错误应为 1 并给出行号和原因。排错先缩减脚本，再对照[开发指南](../../YJY开发指南.md)。

需要新增语言回归用例时按[测试说明](../../../tests/测试覆盖说明.md)选择 tests/cases 子目录，首行写 JSON 注释声明预期，错误行号包含注释。参考[输入用例](../../../tests/cases/F3/unicode.yjy)与[越界用例](../../../tests/cases/F6/bounds.yjy)。

在根目录执行 `python -B tests/run_all.py`。成果页脚本须单独执行。报告修改路径、输入、实测输出、回归结果及未验证项。区分 YJY 程序和 Python 宿主的能力。
