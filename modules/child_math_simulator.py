"""
孩子数学万能模拟器
===================

这个脚本提供一个简单的命令行体验，帮助孩子在加、减、乘、除以及情景题上进行练习。
你可以设置难度、题目数量、是否计时等参数，程序会实时反馈对错并给出小结。

用法示例：
    python -m modules.child_math_simulator --difficulty easy --questions 5 --mode quiz --time-limit 12
"""
from __future__ import annotations

import argparse
import dataclasses
import operator
import random
import time
from typing import Callable, Dict, Iterable, List, Tuple


OperandRange = Tuple[int, int]

DIFFICULTY_RANGES: Dict[str, Dict[str, OperandRange]] = {
    "easy": {"add": (0, 10), "mul": (0, 5)},
    "medium": {"add": (0, 25), "mul": (2, 9)},
    "hard": {"add": (0, 99), "mul": (6, 12)},
}


@dataclasses.dataclass
class MathQuestion:
    prompt: str
    answer: float
    explanation: str

    def is_correct(self, user_answer: str) -> bool:
        try:
            guess = float(user_answer)
        except ValueError:
            return False

        # 容许极小的浮点误差，方便除法练习
        return abs(guess - self.answer) <= max(0.01, abs(self.answer) * 0.001)


class MathKidsSimulator:
    def __init__(
        self,
        *,
        operations: Iterable[str],
        difficulty: str,
        question_count: int,
        mode: str = "practice",
        time_limit: float | None = None,
        allow_negative: bool = False,
        include_word_problems: bool = False,
        seed: int | None = None,
    ) -> None:
        if difficulty not in DIFFICULTY_RANGES:
            raise ValueError(f"未知难度：{difficulty}")

        self.difficulty = difficulty
        self.question_count = question_count
        self.mode = mode
        self.time_limit = time_limit
        self.allow_negative = allow_negative
        self.include_word_problems = include_word_problems
        self.operations = list(operations)

        if seed is not None:
            random.seed(seed)

    def conduct_session(self) -> None:
        print("👋 欢迎来到孩子数学万能模拟器！")
        print(
            f"难度：{self.difficulty}｜模式：{self.mode}｜题数：{self.question_count}｜"
            f"限时：{self.time_limit or '无限制'} 秒"
        )
        print("输入 quit 或 exit 可以提前结束。\n")

        correct_count = 0
        fastest_time = None
        slowest_time = 0.0
        total_time = 0.0

        for index in range(1, self.question_count + 1):
            question = self._generate_question()
            start = time.perf_counter()
            response = input(f"第 {index} 题：{question.prompt} ")
            elapsed = time.perf_counter() - start

            if response.strip().lower() in {"quit", "exit"}:
                print("结束练习，辛苦啦！\n")
                break

            total_time += elapsed
            fastest_time = elapsed if fastest_time is None else min(fastest_time, elapsed)
            slowest_time = max(slowest_time, elapsed)

            timed_out = self.mode == "quiz" and self.time_limit is not None and elapsed > self.time_limit
            if timed_out:
                print(f"⏰ 超时（用时 {elapsed:.1f} 秒），再接再厉！")
                continue

            if question.is_correct(response):
                correct_count += 1
                print("✅ 回答正确！" if not timed_out else "⚠️ 超时但回答正确")
            else:
                print(
                    "❌ 回答不正确。\n"
                    f"正确答案：{question.answer}，技巧提示：{question.explanation}"
                )
            print()

        attempted = min(self.question_count, correct_count + (self.question_count - correct_count))
        accuracy = (correct_count / attempted * 100) if attempted else 0.0

        print("📊 小结：")
        print(f"  回答正确：{correct_count}/{attempted}（准确率 {accuracy:.1f}%）")
        print(f"  平均用时：{(total_time / attempted):.2f} 秒/题" if attempted else "  平均用时：-")
        if fastest_time is not None:
            print(f"  最快：{fastest_time:.2f} 秒 ｜ 最慢：{slowest_time:.2f} 秒")
        print(self._encouragement(accuracy))

    def _generate_question(self) -> MathQuestion:
        available_ops = list(self.operations)
        if self.include_word_problems:
            available_ops.append("word")

        operation = random.choice(available_ops)
        generator = OPERATION_GENERATORS[operation]
        return generator(self.difficulty, self.allow_negative)

    @staticmethod
    def _encouragement(accuracy: float) -> str:
        if accuracy >= 95:
            return "🌟 太棒了！你已经是数学小达人！"
        if accuracy >= 75:
            return "👍 很不错，再练练就更稳了！"
        if accuracy >= 50:
            return "💪 继续坚持，你会越来越快！"
        return "🚀 别灰心，多练习就会进步！"


def _operands(range_pair: OperandRange, allow_negative: bool) -> Tuple[int, int]:
    low, high = range_pair
    a = random.randint(low, high)
    b = random.randint(low, high)
    if allow_negative and random.random() < 0.35:
        a *= -1
    if allow_negative and random.random() < 0.35:
        b *= -1
    return a, b


def _binary_question(
    *,
    operator_name: str,
    symbol: str,
    difficulty: str,
    allow_negative: bool,
    math_op: Callable[[int, int], float],
    operand_range_key: str,
    explanation: str,
) -> MathQuestion:
    operand_range = DIFFICULTY_RANGES[difficulty][operand_range_key]
    left, right = _operands(operand_range, allow_negative)
    answer = math_op(left, right)
    prompt = f"{left} {symbol} {right} = ?"
    return MathQuestion(prompt, answer, explanation)


def addition_question(difficulty: str, allow_negative: bool) -> MathQuestion:
    return _binary_question(
        operator_name="addition",
        symbol="+",
        difficulty=difficulty,
        allow_negative=allow_negative,
        math_op=operator.add,
        operand_range_key="add",
        explanation="把数合起来再算，例如 3 + 4 就是从 3 往前走 4 步。",
    )


def subtraction_question(difficulty: str, allow_negative: bool) -> MathQuestion:
    operand_range = DIFFICULTY_RANGES[difficulty]["add"]
    left, right = _operands(operand_range, allow_negative)
    if not allow_negative and left < right:
        left, right = right, left
    answer = left - right
    prompt = f"{left} - {right} = ?"
    explanation = "先把被减数放在数轴上，再往回退减去的步数。"
    return MathQuestion(prompt, answer, explanation)


def multiplication_question(difficulty: str, allow_negative: bool) -> MathQuestion:
    operand_range = DIFFICULTY_RANGES[difficulty]["mul"]
    left, right = _operands(operand_range, allow_negative)
    answer = left * right
    prompt = f"{left} × {right} = ?"
    explanation = "把乘法看成多次加法，例如 3×4 等于 3+3+3+3。"
    return MathQuestion(prompt, answer, explanation)


def division_question(difficulty: str, allow_negative: bool) -> MathQuestion:
    operand_range = DIFFICULTY_RANGES[difficulty]["mul"]
    divisor, quotient = _operands(operand_range, False)
    divisor = max(1, abs(divisor))  # 避免除以零
    dividend = divisor * quotient
    if allow_negative and random.random() < 0.5:
        dividend *= -1
    answer = dividend / divisor
    prompt = f"{dividend} ÷ {divisor} = ?"
    explanation = "除法就是平均分或看能装几组，可以用乘法检验答案。"
    return MathQuestion(prompt, answer, explanation)


def word_problem_question(difficulty: str, allow_negative: bool) -> MathQuestion:
    kids = ["小米", "小杰", "安安", "朵拉"]
    items = ["贴纸", "苹果", "铅笔", "小汽车"]
    kid = random.choice(kids)
    item = random.choice(items)
    base_range = DIFFICULTY_RANGES[difficulty]["add"]
    first, second = _operands(base_range, allow_negative=False)

    if random.random() < 0.5:
        total = first + second
        prompt = f"{kid} 有 {first} 个{item}，又得到了 {second} 个，现在有多少个？"
        answer = total
        explanation = "把得到的数量加起来即可。"
    else:
        larger = max(first, second)
        smaller = min(first, second)
        remaining = larger - smaller
        prompt = f"{kid} 有 {larger} 个{item}，送出 {smaller} 个后还剩多少？"
        answer = remaining
        explanation = "送出去就要用减法，剩余=原有-送出。"
    return MathQuestion(prompt, answer, explanation)


OPERATION_GENERATORS: Dict[str, Callable[[str, bool], MathQuestion]] = {
    "addition": addition_question,
    "subtraction": subtraction_question,
    "multiplication": multiplication_question,
    "division": division_question,
    "word": word_problem_question,
}


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="命令行数学万能模拟器（儿童友好版）")
    parser.add_argument(
        "--operations",
        nargs="+",
        default=["addition", "subtraction", "multiplication", "division"],
        choices=list(OPERATION_GENERATORS.keys()),
        help="要包含的题型，默认四则运算",
    )
    parser.add_argument("--difficulty", default="medium", choices=list(DIFFICULTY_RANGES.keys()))
    parser.add_argument("--questions", type=int, default=10, help="题目数量")
    parser.add_argument("--mode", choices=["practice", "quiz"], default="practice", help="练习或计时测验")
    parser.add_argument(
        "--time-limit",
        type=float,
        default=None,
        help="测验模式下的单题时间限制（秒）",
    )
    parser.add_argument("--allow-negative", action="store_true", help="是否允许出现负数")
    parser.add_argument("--include-word-problems", action="store_true", help="混合情景应用题")
    parser.add_argument("--seed", type=int, default=None, help="可选的随机种子，方便复现题目")
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> None:
    args = parse_args(argv)
    simulator = MathKidsSimulator(
        operations=args.operations,
        difficulty=args.difficulty,
        question_count=args.questions,
        mode=args.mode,
        time_limit=args.time_limit,
        allow_negative=args.allow_negative,
        include_word_problems=args.include_word_problems,
        seed=args.seed,
    )
    simulator.conduct_session()


if __name__ == "__main__":
    main()
