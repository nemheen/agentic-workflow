import os
import pandas as pd
import numpy as np
import pathlib as Path
import argparse
import sys
import time
import ollama
import hashlib
import json
import re
from datetime import datetime
from pydantic import BaseModel, Field, ValidationError
from typing import Literal
from concurrent.futures import ThreadPoolExecutor


MODEL = "qwen3:8b"

MAX_TURNS = 10

SYSTEM_PROMPT = """You are a helpful assistant with tools for listing files, reading files, and checking the time.
Use them to find facts instead of guessing. If the tools can't answer, say "I don't know"."""

TOOLS = [
    {"type": "function", "function": {
        "name": "list_files",
        "description": "List the names of files in a directory. Use '.' for the current folder.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Directory path. Defaults to '.'"}},
            "required": [],
        },
    }},
    {"type": "function", "function": {
        "name": "read_file",
        "description": "Read a text file and return its contents (first 5000 characters).",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path to the file, e.g. 'model_call.py'"}},
            "required": ["path"],
        },
    }},
    {"type": "function", "function": {
        "name": "get_time",
        "description": "Get the current local date and time.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    }},
]

try:
    if ollama.Client().list():
        print("Ollama is running.")
    else:
        print("Ollama is not running.")
except Exception as e:
    print(f"Error checking Ollama status: {e}")
    

ROOT = os.getcwd()
OUT_DIR = "out"

MODELS = ["qwen3:8b", "llama3.1:8b", "mistral:7b"]

def read_file(path):
    """Read a text file (first 5000 characters)."""
    with open(path, encoding="utf-8") as f:
        return f.read()[:5000]


def list_files(path="."):
    """List all files in a directory."""
    return "\n".join(sorted(os.listdir(path)))

def get_time():
    """Get the current time formatted as a string."""
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

def edit_file(file_path, args):
    """Edit a markdown file based on the provided arguments."""

    new_content = (
        f"# Model: {args.model}\n"
        f"# Mode: {args.mode}\n"
        f"# Think: {args.think}\n"
        f"# Temperature: {args.temp}\n"
        f"# Seed: {args.seed}\n\n"
    )

    try:
        if args.mode == "update":
            # Replace the entire file
            new_content += (
                "# This file has been updated based on the provided arguments.\n"
            )

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(new_content)

            print(f"File {file_path} has been updated.")

        elif args.mode == "append":
            # Read existing content
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            section_title = args.section

            # Section heading
            heading = f"## {section_title}"

            if heading not in content:
                # Section doesn't exist → create it at the end
                content = content.rstrip() + f"\n\n{heading}\n\n"

            # Find the section
            start = content.index(heading) + len(heading)
            # Find the next ## heading
            next_section = content.find("\n## ", start)
            if next_section == -1:
                # Current section is the last section
                end = len(content)
            else:
                end = next_section

            # Content to append
            append_content = (
                "\n"
                "# This content has been appended based on the provided arguments.\n"
                f"{new_content}"
            )

            # Insert before the next section
            content = (
                content[:end].rstrip()
                + "\n"
                + append_content
                + "\n"
                + content[end:]
            )

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

            print(f"Content appended to section '{section_title}' in {file_path}.")

    except Exception as e:
        print(f"Error editing file {file_path}: {e}")

TOOL_FUNCS = {"list_files": list_files, "read_file": read_file, "get_time": get_time}



def run_tool(name, args):
    func = TOOL_FUNCS.get(name)
    if func is None:
        return f"Unknown tool: {name}"
    try:
        return str(func(**(args or {})))
    except Exception as e:
        return f"{type(e).__name__}: {e}"

def run_agent(task):
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": task}]
    for turn in range(1, MAX_TURNS + 1):
        print(f"\n--- turn {turn} ---")

        # 1. Call the model
        response = ollama.chat(model=MODEL, messages=messages, tools=TOOLS)
        msg = response.message
        messages.append(msg)
        if msg.content:
            print(f"[model] {msg.content}")

        # 2. Done? No tool calls means finished
        if not msg.tool_calls:
            return msg.content

        # 3 + 4. Read each tool call and run it
        for call in msg.tool_calls:
            name, args = call.function.name, call.function.arguments
            print(f"[tool]   {name}({json.dumps(args)})")
            output = run_tool(name, args)
            print(f"[result] {output[:200]}")
            # 5. Add the result back
            messages.append({"role": "tool", "content": output, "tool_name": name})

    return f"Stopped: hit MAX_TURNS ({MAX_TURNS})"


if __name__ == "__main__":
    task = " ".join(sys.argv[1:]) or "What files are in this folder, and what does model_call.py import?"
    print("\n[final]", run_agent(task))
