#!/usr/bin/env python3
"""Extend tests.json to 30 sets (300 questions) per language.

Existing questions are preserved. The generated bank covers basic syntax,
expressions, collections, types and operators for every supported language.
"""

import json
import random
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "backend/app/modules/tests/data/tests.json"
SETS_TARGET = 30


LANG = {
    "python": {
        "print": lambda expression: f"print({expression})",
        "strlen": lambda value: f'len("{value}")',
        "array_len": lambda values: f"len([{', '.join(map(str, values))}])",
        "index": lambda values, index: f"[{', '.join(map(str, values))}][{index}]",
        "concat": lambda left, right: f'"{left}" + "{right}"',
        "division": lambda left, right: f"{left} // {right}",
        "bool": lambda value: "True" if value else "False",
        "types": [("int", "str", "float"), ("str", "int", "bool"), ("float", "int", "str"), ("bool", "int", "str")],
        "literals": ["42", '"text"', "3.14", "True"],
    },
    "java": {
        "print": lambda expression: f"System.out.println({expression});",
        "strlen": lambda value: f'"{value}".length()',
        "array_len": lambda values: f"new int[]{{{', '.join(map(str, values))}}}.length",
        "index": lambda values, index: f"new int[]{{{', '.join(map(str, values))}}}[{index}]",
        "concat": lambda left, right: f'"{left}" + "{right}"',
        "division": lambda left, right: f"{left} / {right}",
        "bool": lambda value: "true" if value else "false",
        "types": [("int", "String", "double"), ("String", "int", "boolean"), ("double", "int", "String"), ("boolean", "int", "String")],
        "literals": ["42", '"text"', "3.14", "true"],
    },
    "cpp": {
        "print": lambda expression: f"std::cout << {expression} << std::endl;",
        "strlen": lambda value: f'std::string("{value}").size()',
        "array_len": lambda values: f"std::vector<int>{{{', '.join(map(str, values))}}}.size()",
        "index": lambda values, index: f"std::vector<int>{{{', '.join(map(str, values))}}}[{index}]",
        "concat": lambda left, right: f'std::string("{left}") + "{right}"',
        "division": lambda left, right: f"{left} / {right}",
        "bool": lambda value: "true" if value else "false",
        "types": [("int", "std::string", "double"), ("const char*", "int", "bool"), ("double", "int", "const char*"), ("bool", "int", "const char*")],
        "literals": ["42", '"text"', "3.14", "true"],
    },
    "c": {
        "print": lambda expression: f'printf("%d\\n", {expression});',
        "strlen": lambda value: f'strlen("{value}")',
        "array_len": lambda values: f"sizeof(int[{values[0]}]) / sizeof(int)",
        "array_len_value": lambda values: values[0],
        "index": lambda values, index: f"int a[] = {{{', '.join(map(str, values))}}}; a[{index}]",
        "concat": lambda left, right: f'strcmp("{left}", "{right}")',
        "division": lambda left, right: f"{left} / {right}",
        "bool": lambda value: "1" if value else "0",
        "types": [("int", "char *", "double"), ("char *", "int", "float"), ("double", "int", "char *"), ("int", "char *", "float")],
        "literals": ["42", '"text"', "3.14", "1"],
    },
    "csharp": {
        "print": lambda expression: f"Console.WriteLine({expression});",
        "strlen": lambda value: f'"{value}".Length',
        "array_len": lambda values: f"new[] {{{', '.join(map(str, values))}}}.Length",
        "index": lambda values, index: f"new[] {{{', '.join(map(str, values))}}}[{index}]",
        "concat": lambda left, right: f'"{left}" + "{right}"',
        "division": lambda left, right: f"{left} / {right}",
        "bool": lambda value: "true" if value else "false",
        "types": [("int", "string", "double"), ("string", "int", "bool"), ("double", "int", "string"), ("bool", "int", "string")],
        "literals": ["42", '"text"', "3.14", "true"],
    },
    "javascript": {
        "print": lambda expression: f"console.log({expression});",
        "strlen": lambda value: f'"{value}".length',
        "array_len": lambda values: f"[{', '.join(map(str, values))}].length",
        "index": lambda values, index: f"[{', '.join(map(str, values))}][{index}]",
        "concat": lambda left, right: f'"{left}" + "{right}"',
        "division": lambda left, right: f"Math.floor({left} / {right})",
        "bool": lambda value: "true" if value else "false",
        "types": [("number", "string", "boolean"), ("string", "number", "boolean"), ("number", "string", "boolean"), ("object", "number", "string")],
        "literals": ["42", '"text"', "true", "{}"],
    },
    "rust": {
        "print": lambda expression: f'println!("{{}}", {expression});',
        "strlen": lambda value: f'"{value}".len()',
        "array_len": lambda values: f"vec![{', '.join(map(str, values))}].len()",
        "index": lambda values, index: f"vec![{', '.join(map(str, values))}][{index}]",
        "concat": lambda left, right: f'format!("{{}}{{}}", "{left}", "{right}")',
        "division": lambda left, right: f"{left} / {right}",
        "bool": lambda value: "true" if value else "false",
        "types": [("i32", "&str", "f64"), ("&str", "i32", "bool"), ("f64", "i32", "&str"), ("bool", "i32", "&str")],
        "literals": ["42", '"text"', "3.14", "true"],
    },
    "go": {
        "print": lambda expression: f"fmt.Println({expression})",
        "strlen": lambda value: f'len("{value}")',
        "array_len": lambda values: f"len([]int{{{', '.join(map(str, values))}}})",
        "index": lambda values, index: f"[]int{{{', '.join(map(str, values))}}}[{index}]",
        "concat": lambda left, right: f'"{left}" + "{right}"',
        "division": lambda left, right: f"{left} / {right}",
        "bool": lambda value: "true" if value else "false",
        "types": [("int", "string", "float64"), ("string", "int", "bool"), ("float64", "int", "string"), ("bool", "int", "string")],
        "literals": ["42", '"text"', "3.14", "true"],
    },
}


def add_question(question, correct, distractors, rng):
    options = [str(correct)]
    for item in distractors:
        value = str(item)
        if value not in options:
            options.append(value)
    if len(options) < 3 and isinstance(correct, (int, float)) and not isinstance(correct, bool):
        for delta in (2, 3, 4):
            value = str(correct + delta)
            if value not in options:
                options.append(value)
            if len(options) == 3:
                break
    if len(options) < 3:
        for suffix in (" (другое)", " (неверно)"):
            value = f"{correct}{suffix}"
            if value not in options:
                options.append(value)
            if len(options) == 3:
                break
    rng.shuffle(options)
    return {
        "question": question,
        "options": options,
        "correct_index": options.index(str(correct)),
        "explanation": None,
    }


def generated_questions(slug: str, rng: random.Random) -> list[dict]:
    cfg = LANG[slug]
    questions: list[dict] = []

    for variant in range(25):
        a = 2 + variant % 9
        b = 3 + (variant * 2) % 7
        c = 1 + (variant * 3) % 5
        expression = f"{a} + {b} * {c}"
        questions.append(
            add_question(
                f"Что выведет код: {cfg['print'](expression)}",
                a + b * c,
                [a + b + c, a * b + c],
                rng,
            )
        )

        expression = f"({a} + {b}) * {c}"
        questions.append(
            add_question(
                f"Что выведет код: {cfg['print'](expression)}",
                (a + b) * c,
                [a + b + c, a * b + c],
                rng,
            )
        )

        left = 10 + variant
        right = 2 + variant % 5
        expression = f"{left} % {right}"
        questions.append(
            add_question(
                f"Что выведет код: {cfg['print'](expression)}",
                left % right,
                [left % right + 1, left % right + 2],
                rng,
            )
        )

        left = 20 + variant * 3
        right = 2 + variant % 4
        expression = cfg["division"](left, right)
        questions.append(
            add_question(
                f"Что выведет код: {cfg['print'](expression)}",
                left // right,
                [left // right + 1, left // right + 2],
                rng,
            )
        )

        text = "abcde"[: 2 + variant % 4] + str(variant)
        questions.append(
            add_question(
                f"Что выведет код: {cfg['print'](cfg['strlen'](text))}",
                len(text),
                [len(text) + 1, len(text) - 1],
                rng,
            )
        )

        values = [variant + 1, variant + 2, variant + 3]
        array_len = cfg.get("array_len_value", len)(values)
        questions.append(
            add_question(
                f"Что выведет код: {cfg['print'](cfg['array_len'](values))}",
                array_len,
                [array_len + 1, array_len - 1],
                rng,
            )
        )

        index = variant % 3
        questions.append(
            add_question(
                f"Что выведет код: {cfg['print'](cfg['index'](values, index))}",
                values[index],
                [values[(index + 1) % 3], values[(index + 2) % 3]],
                rng,
            )
        )

        left_bool = f"{variant + 1} > {variant + 2}"
        right_bool = f"{variant + 2} < {variant + 3}"
        if slug == "python":
            operator = "and" if variant % 2 == 0 else "or"
            correct = (variant + 1 > variant + 2) and (variant + 2 < variant + 3)
            if operator == "or":
                correct = (variant + 1 > variant + 2) or (variant + 2 < variant + 3)
            expression = f"{left_bool} {operator} {right_bool}"
            correct_value = cfg["bool"](correct)
            distractors = [cfg["bool"](not correct), "ошибка"]
        elif slug == "c":
            operator = "&&" if variant % 2 == 0 else "||"
            correct = (variant + 1 > variant + 2) and (variant + 2 < variant + 3)
            if operator == "||":
                correct = (variant + 1 > variant + 2) or (variant + 2 < variant + 3)
            expression = f"({left_bool}) {operator} ({right_bool})"
            correct_value = "1" if correct else "0"
            distractors = ["0" if correct else "1", "ошибка"]
        else:
            operator = "&&" if variant % 2 == 0 else "||"
            correct = (variant + 1 > variant + 2) and (variant + 2 < variant + 3)
            if operator == "||":
                correct = (variant + 1 > variant + 2) or (variant + 2 < variant + 3)
            expression = f"({left_bool}) {operator} ({right_bool})"
            correct_value = cfg["bool"](correct)
            distractors = [cfg["bool"](not correct), "ошибка"]
        questions.append(
            add_question(
                f"Что выведет код: {cfg['print'](expression)}",
                correct_value,
                distractors,
                rng,
            )
        )

        if slug == "c":
            text = f"word{variant}"
            questions.append(
                add_question(
                    f'Что вернёт код: {cfg["concat"](text, text)}',
                    0,
                    [1, -1],
                    rng,
                )
            )
        else:
            left = f"ab{variant}"
            right = f"cd{variant}"
            questions.append(
                add_question(
                    f"Что выведет код: {cfg['print'](cfg['concat'](left, right))}",
                    left + right,
                    [right + left, f"{left} {right}"],
                    rng,
                )
            )

        literal_index = variant % 4
        if literal_index == 0:
            literal = str(40 + variant)
        elif literal_index == 1:
            literal = f'"text{variant}"'
        elif literal_index == 2:
            literal = f"{3.14 + variant / 100:.2f}"
        else:
            literal = (
                f"{{ value: {variant} }}"
                if slug == "javascript"
                else f"{variant + 1} > 0"
            )
        correct_type, first_type, second_type = cfg["types"][literal_index]
        questions.append(
            add_question(
                f"Какой тип у значения `{literal}` в {slug}?",
                correct_type,
                [first_type, second_type],
                rng,
            )
        )

    assert len(questions) == 250
    texts = [item["question"] for item in questions]
    duplicates = [text for text in set(texts) if texts.count(text) > 1]
    if duplicates:
        print("duplicates", slug, duplicates[:5])
    assert len(texts) == len(set(texts)), f"duplicate questions in {slug}"
    return questions


def main() -> None:
    payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    rng = random.Random(20261208)
    for language in payload["languages"]:
        slug = language["slug"]
        existing = len(language["test_sets"])
        if existing >= SETS_TARGET:
            continue
        questions = generated_questions(slug, rng)
        cursor = 0
        for set_index in range(existing, SETS_TARGET):
            chunk = questions[cursor : cursor + 10]
            cursor += 10
            language["test_sets"].append(
                {
                    "title": f"Тест {set_index + 1}",
                    "difficulty": (
                        "easy"
                        if set_index < 10
                        else "medium"
                        if set_index < 20
                        else "hard"
                    ),
                    "questions": chunk,
                }
            )
        for set_data in language["test_sets"]:
            assert len(set_data["questions"]) == 10
            for question in set_data["questions"]:
                assert len(question["options"]) == 3
                assert 0 <= question["correct_index"] < 3
        print(slug, len(language["test_sets"]), sum(len(s["questions"]) for s in language["test_sets"]))
    DATA_FILE.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
