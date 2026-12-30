import ast
import json
import operator

from app.search import search

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def calculator(expression):
    def solve(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](solve(node.left), solve(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -solve(node.operand)
        raise ValueError("Only numbers, brackets and + - * / are allowed.")

    return solve(ast.parse(expression, mode="eval").body)


def make_tool(name, description, argument):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {argument: {"type": "string"}},
                "required": [argument],
            },
        },
    }


TOOLS = [
    make_tool("search_documents", "Search the uploaded PDFs.", "query"),
    make_tool("calculator", "Evaluate an arithmetic expression.", "expression"),
]


def run_tool(name, arguments, seen):
    try:
        args = json.loads(arguments)
        if name == "search_documents":
            if not args["query"].strip():
                return "Error: query is empty"
            hits = search(args["query"])
            for hit in hits:
                seen[hit["chunk_id"]] = hit
            return hits
        if name == "calculator":
            return calculator(args["expression"])
        return f"Error: unknown tool {name}"
    except Exception as error:
        return f"Error: {error}"