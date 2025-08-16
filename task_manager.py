import json
import os
from datetime import datetime, timedelta
from difflib import get_close_matches

DATA_FILE = "`task_manager.json"
DATE_FORMAT = "%Y-%m-%d %H:%M"

# ANSI color codes for priorities
COLOR_RESET = "\033[0m"
COLOR_GREEN = "\033[32m"
COLOR_YELLOW = "\033[0;33m"
COLOR_RED = "\033[31m"
COLOR_MAP = {"Low": COLOR_GREEN, "Medium": COLOR_YELLOW, "High": COLOR_RED}
STRIKE = "\033[9m"


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"boards": {"Inbox": []}, "active_board": "Inbox"}


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def parse_due_date(due):
    if not due or due.strip() == "":
        return None
    try:
        return datetime.strptime(due, DATE_FORMAT)
    except:
        try:
            return datetime.strptime(due, "%Y-%m-%d")
        except:
            return None


def format_due_date(due):
    if not due:
        return "No due date"
    dt = parse_due_date(due)
    if dt:
        return dt.strftime(DATE_FORMAT)
    return due


def colorize_priority(priority):
    return f"{COLOR_MAP.get(priority, '')}{priority}{COLOR_RESET}"


def mark_completed(text, completed):
    if completed:
        return f"{STRIKE}{text}{COLOR_RESET}"
    else:
        return text


def notify_due_tasks(data):
    now = datetime.now()
    upcoming = []
    for board, tasks in data["boards"].items():
        for t in tasks:
            due = parse_due_date(t.get("due"))
            if not t.get("checked") and due and due < now + timedelta(days=1):
                upcoming.append((board, t["title"], t.get("due")))
            for sub in t.get("subtasks", []):
                sub_due = parse_due_date(sub.get("due"))
                if (
                    not sub.get("checked")
                    and sub_due
                    and sub_due < now + timedelta(days=1)
                ):
                    upcoming.append(
                        (
                            board,
                            f"Subtask: {sub['title']} (of {t['title']})",
                            sub.get("due"),
                        )
                    )
    if upcoming:
        print("\n🔔 Upcoming or overdue tasks in next 24 hours:")
        for board, title, due in sorted(upcoming, key=lambda x: x[2]):
            print(f"- [{board}] {title} (Due: {due})")
        print()


def add_board(data):
    name = input("New board name: ").strip()
    if not name:
        print("Board name cannot be empty.")
        return
    if name in data["boards"]:
        print("Board already exists.")
        return
    data["boards"][name] = []
    print(f"Added board '{name}'.")


def fuzzy_choice(options, prompt="Type your choice: "):
    user_input = input(prompt).strip()
    if not user_input:
        return None
    if user_input in options:
        return user_input
    matches = get_close_matches(user_input, options, n=1, cutoff=0.7)
    if matches:
        print(f"Assuming you meant: {matches[0]}")
        return matches[0]
    print("No match found.")
    return None


def list_boards(data):
    for i, b in enumerate(data["boards"], 1):
        print(f"{i}. {b}")


def switch_board(data):
    list_boards(data)
    choice = fuzzy_choice(list(data["boards"]), "Enter board to switch: ")
    if choice and choice in data["boards"]:
        data["active_board"] = choice
        print(f"Active board is now: {choice}")
    else:
        print("Board not found.")


def delete_board(data):
    name = input("Enter board to delete: ").strip()
    if name == "Inbox":
        print("Cannot delete Inbox board.")
        return
    if name not in data["boards"]:
        name = fuzzy_choice(list(data["boards"]), "Select board to delete: ")
    if name and name in data["boards"]:
        del data["boards"][name]
        if data["active_board"] == name:
            data["active_board"] = "Inbox"
        print(f"Deleted board {name}")
    else:
        print("Board not found.")


def _process_due_input(s):
    s = s.strip()
    if not s:
        return None
    if len(s) == 10:
        s += " 23:59"
    return s


def _get_priority(s):
    s = s.strip().capitalize()
    return s if s in ("Low", "Medium", "High") else "Medium"


def add_task(data):
    board = data["active_board"]
    title = input("Task title: ").strip()
    if not title:
        print("Title required")
        return
    desc = input("Description (optional): ").strip()
    due = _process_due_input(input(f"Due date and time ({DATE_FORMAT}) [optional]: "))
    priority = _get_priority(
        input("Priority (Low/Medium/High) [default Medium]: ") or "Medium"
    )
    subtasks = []
    subtasks_input = input("Add subtasks? (comma separated) Optional: ").strip()
    if subtasks_input:
        for s in subtasks_input.split(","):
            sub_title = s.strip()
            if not sub_title:
                continue
            sub_desc = input(
                f"Description for subtask '{sub_title}' (optional): "
            ).strip()
            sub_due = _process_due_input(
                input(f"Due date/time for subtask '{sub_title}' [optional]: ")
            )
            sub_priority = _get_priority(
                input(
                    f"Priority for subtask '{sub_title}' (Low/Medium/High) [default Medium]: "
                )
                or "Medium"
            )
            subtasks.append(
                {
                    "title": sub_title,
                    "checked": False,
                    "due": sub_due,
                    "priority": sub_priority,
                    "description": sub_desc,
                }
            )
    task = {
        "title": title,
        "description": desc,
        "due": due,
        "priority": priority,
        "checked": False,
        "created": datetime.now().strftime(DATE_FORMAT),
        "subtasks": subtasks,
    }
    data["boards"][board].append(task)
    print("Task added.")


def quick_add(data):
    board = data["active_board"]
    s = input("Add quickly (title|desc|due|priority|subtasks): ").strip()
    parts = [p.strip() for p in s.split("|")]
    if len(parts) < 1:
        print("Title is required")
        return
    title = parts[0]
    desc = parts[1] if len(parts) > 1 else ""
    due = _process_due_input(parts[2]) if len(parts) > 2 else None
    priority = _get_priority(parts[3]) if len(parts) > 3 else "Medium"
    subtasks = []
    if len(parts) > 4 and parts[4]:
        for sub in parts[4].split(","):
            subtasks.append(
                {
                    "title": sub.strip(),
                    "checked": False,
                    "due": None,
                    "priority": "Medium",
                    "description": "",
                }
            )
    task = {
        "title": title,
        "description": desc,
        "due": due,
        "priority": priority,
        "checked": False,
        "created": datetime.now().strftime(DATE_FORMAT),
        "subtasks": subtasks,
    }
    data["boards"][board].append(task)
    print("Task added.")


def _print_task(task, idx=None, board=None, show_subtasks=True, subtasks_filter=None):
    status = "[x]" if task.get("checked") else "[ ]"
    due_disp = format_due_date(task.get("due"))
    priority_colored = colorize_priority(task.get("priority", "Medium"))
    prefix = f"{idx}. " if idx is not None else ""
    board_part = f"[{board}] " if board else ""
    title_text = task["title"]
    if task.get("checked"):
        title_text = f"{STRIKE}{title_text}{COLOR_RESET}"
    print(
        f"{prefix}{status} {board_part}{title_text} | Due: {due_disp} | Priority: {priority_colored}{COLOR_RESET}"
    )
    if task.get("description"):
        print(f"   Description: {task['description']}")
    if show_subtasks and task.get("subtasks"):
        filtered_subtasks = task["subtasks"]
        if subtasks_filter is not None:
            filtered_subtasks = [st for st in task["subtasks"] if subtasks_filter(st)]
        for sidx, sub in enumerate(filtered_subtasks, 1):
            sstatus = "[x]" if sub.get("checked") else "[ ]"
            s_due_disp = format_due_date(sub.get("due"))
            s_priority_colored = colorize_priority(sub.get("priority", "Medium"))
            s_title_text = sub["title"]
            if sub.get("checked"):
                s_title_text = f"{STRIKE}{s_title_text}{COLOR_RESET}"
            print(
                f"     {sidx}. {sstatus} {s_priority_colored}{s_title_text}{COLOR_RESET} | Due: {s_due_disp}"
            )
            if sub.get("description"):
                print(f"        Desc: {sub['description']}")


def list_tasks(data):
    board = data["active_board"]
    tasks = data["boards"][board]
    print(f"--- Tasks in {board} ---")
    for idx, t in enumerate(tasks, 1):
        _print_task(t, idx)


def timeline_view(data):
    all_tasks = []
    for board, tasks in data["boards"].items():
        for t in tasks:
            t_copy = t.copy()
            t_copy["board"] = board
            all_tasks.append(t_copy)
    all_tasks.sort(key=lambda x: parse_due_date(x.get("due")) or datetime.max)
    print("--- Timeline View ---")
    for idx, t in enumerate(all_tasks, 1):
        _print_task(t, idx, t.get("board"))


def move_task(data):
    list_boards(data)
    from_board = fuzzy_choice(list(data["boards"]), "From board: ")
    if not from_board:
        print("Invalid board")
        return
    to_board = fuzzy_choice(list(data["boards"]), "To board: ")
    if not to_board:
        print("Invalid board")
        return
    tasks = data["boards"][from_board]
    if not tasks:
        print("No tasks in board")
        return
    for idx, task in enumerate(tasks, 1):
        print(f"{idx}. {task['title']}")
    sel = input("Select task to move (number or title): ").strip()
    idx = None
    if sel.isdigit() and 1 <= int(sel) <= len(tasks):
        idx = int(sel) - 1
    else:
        matches = get_close_matches(sel, [t["title"] for t in tasks], n=1, cutoff=0.6)
        if matches:
            idx = next(
                (i for i, t in enumerate(tasks) if t["title"] == matches[0]), None
            )
    if idx is None:
        print("Task not found")
        return
    task = tasks.pop(idx)
    data["boards"][to_board].append(task)
    print("Task moved")


def delete_task(data):
    tasks = data["boards"][data["active_board"]]
    if not tasks:
        print("No tasks to delete")
        return
    for idx, task in enumerate(tasks, 1):
        print(f"{idx}. {task['title']}")
    sel = input("Select task to delete (number or title): ").strip()
    idx = None
    if sel.isdigit() and 1 <= int(sel) <= len(tasks):
        idx = int(sel) - 1
    else:
        matches = get_close_matches(sel, [t["title"] for t in tasks], n=1, cutoff=0.6)
        if matches:
            idx = next(
                (i for i, t in enumerate(tasks) if t["title"] == matches[0]), None
            )
    if idx is None:
        print("Task not found")
        return
    task = tasks[idx]
    if task.get("subtasks"):
        # Subtask delete option
        if input("Delete a subtask instead? (y/n): ").strip().lower() == "y":
            for sidx, sub in enumerate(task["subtasks"], 1):
                print(f"  {sidx}. {sub['title']}")
            sel_sub = input("Select subtask to delete (number or title): ").strip()
            subidx = None
            if sel_sub.isdigit() and 1 <= int(sel_sub) <= len(task["subtasks"]):
                subidx = int(sel_sub) - 1
            else:
                matches = get_close_matches(
                    sel_sub, [s["title"] for s in task["subtasks"]], n=1, cutoff=0.6
                )
                if matches:
                    subidx = next(
                        (
                            i
                            for i, s in enumerate(task["subtasks"])
                            if s["title"] == matches[0]
                        ),
                        None,
                    )
            if subidx is not None:
                del task["subtasks"][subidx]
                print("Subtask deleted.")
                save_data(data)
                return
            else:
                print("Subtask not found.")
                return
    # Delete whole task
    del tasks[idx]
    print("Task deleted.")


def edit_task(data):
    tasks = data["boards"][data["active_board"]]
    if not tasks:
        print("No tasks to edit")
        return
    for idx, task in enumerate(tasks, 1):
        print(f"{idx}. {task['title']}")
    sel = input("Select task to edit (number or title): ").strip()
    idx = None
    if sel.isdigit() and 1 <= int(sel) <= len(tasks):
        idx = int(sel) - 1
    else:
        matches = get_close_matches(sel, [t["title"] for t in tasks], n=1, cutoff=0.6)
        if matches:
            idx = next(
                (i for i, t in enumerate(tasks) if t["title"] == matches[0]), None
            )
    if idx is None:
        print("Task not found")
        return
    task = tasks[idx]
    print("Leave blank to keep current value.")
    title = input(f"Title [{task['title']}]: ").strip() or task["title"]
    desc = input(f"Description [{task.get('description', '')}]: ").strip() or task.get(
        "description", ""
    )
    due = _process_due_input(
        input(f"Due [{format_due_date(task.get('due'))}]: ").strip()
    ) or task.get("due")
    priority = _get_priority(
        input(f"Priority [{task.get('priority', 'Medium')}]: ").strip()
        or task.get("priority", "Medium")
    )
    task["title"] = title
    task["description"] = desc
    task["due"] = due
    task["priority"] = priority

    if task.get("subtasks"):
        print("\nSubtasks:")
        for i, st in enumerate(task["subtasks"], 1):
            print(f"{i}. {st['title']}")
        if input("Edit subtasks? (y/n): ").lower() == "y":
            for sub in task["subtasks"]:
                t = input(f"Subtask title [{sub['title']}]: ").strip() or sub["title"]
                d = _process_due_input(
                    input(f"Subtask due [{format_due_date(sub.get('due'))}]: ").strip()
                ) or sub.get("due")
                p = _get_priority(
                    input(
                        f"Subtask priority [{sub.get('priority', 'Medium')}]: "
                    ).strip()
                    or sub.get("priority", "Medium")
                )
                desc_sub = input(
                    f"Subtask description [{sub.get('description', '')}]: "
                ).strip() or sub.get("description", "")
                sub["title"] = t
                sub["due"] = d
                sub["priority"] = p
                sub["description"] = desc_sub
            if input("Add new subtasks? (y/n): ").lower() == "y":
                new_subs = input("Enter new subtasks (comma separated): ").strip()
                for s in new_subs.split(","):
                    s = s.strip()
                    if not s:
                        continue
                    d = _process_due_input(
                        input(f"Due date/time for subtask '{s}' [optional]: ").strip()
                    )
                    p = _get_priority(
                        input(
                            f"Priority for subtask '{s}' (Low/Medium/High) [default Medium]: "
                        ).strip()
                        or "Medium"
                    )
                    desc_sub = input(
                        f"Description for subtask '{s}' [optional]: "
                    ).strip()
                    task["subtasks"].append(
                        {
                            "title": s,
                            "checked": False,
                            "due": d,
                            "priority": p,
                            "description": desc_sub,
                        }
                    )

    else:
        if input("Add subtasks? (y/n): ").lower() == "y":
            task["subtasks"] = []
            new_subs = input("Enter new subtasks (comma separated): ").strip()
            for s in new_subs.split(","):
                s = s.strip()
                if not s:
                    continue
                d = _process_due_input(
                    input(f"Due date/time for subtask '{s}' [optional]: ").strip()
                )
                p = _get_priority(
                    input(
                        f"Priority for subtask '{s}' (Low/Medium/High) [default Medium]: "
                    ).strip()
                    or "Medium"
                )
                desc_sub = input(f"Description for subtask '{s}' [optional]: ").strip()
                task["subtasks"].append(
                    {
                        "title": s,
                        "checked": False,
                        "due": d,
                        "priority": p,
                        "description": desc_sub,
                    }
                )

    print("Task updated.")


def check_uncheck_task(data, check=True):
    tasks = data["boards"][data["active_board"]]
    if not tasks:
        print("No tasks.")
        return
    for i, task in enumerate(tasks, 1):
        print(f"{i}. {task['title']} [{'x' if task.get('checked') else ' '}]")
    sel = input(
        f"Select task to {'check' if check else 'uncheck'} (number or title): "
    ).strip()
    idx = None
    if sel.isdigit() and 1 <= int(sel) <= len(tasks):
        idx = int(sel) - 1
    else:
        matches = get_close_matches(sel, [t["title"] for t in tasks], n=1, cutoff=0.6)
        if matches:
            idx = next(
                (i for i, t in enumerate(tasks) if t["title"] == matches[0]), None
            )
    if idx is None:
        print("Task not found.")
        return
    tasks[idx]["checked"] = check
    print("Task updated.")
    if (
        tasks[idx].get("subtasks")
        and input("Also update all subtasks? (y/n): ").lower() == "y"
    ):
        for sub in tasks[idx]["subtasks"]:
            sub["checked"] = check


def subtask_toggle(data):
    tasks = data["boards"][data["active_board"]]
    if not tasks:
        print("No tasks.")
        return
    for i, task in enumerate(tasks, 1):
        print(f"{i}. {task['title']}")
    sel = input("Select task for subtasks (number or title): ").strip()
    idx = None
    if sel.isdigit() and 1 <= int(sel) <= len(tasks):
        idx = int(sel) - 1
    else:
        matches = get_close_matches(sel, [t["title"] for t in tasks], n=1, cutoff=0.6)
        if matches:
            idx = next(
                (i for i, t in enumerate(tasks) if t["title"] == matches[0]), None
            )
    if idx is None:
        print("Task not found.")
        return
    task = tasks[idx]
    if not task.get("subtasks"):
        print("No subtasks.")
        return
    for i, sub in enumerate(task["subtasks"], 1):
        print(f"{i}. {sub['title']} [{'x' if sub.get('checked') else ' '}]")
    sel = input("Select subtask to toggle (number or title): ").strip()
    sidx = None
    if sel.isdigit() and 1 <= int(sel) <= len(task["subtasks"]):
        sidx = int(sel) - 1
    else:
        matches = get_close_matches(
            sel, [s["title"] for s in task["subtasks"]], n=1, cutoff=0.6
        )
        if matches:
            sidx = next(
                (i for i, s in enumerate(task["subtasks"]) if s["title"] == matches[0]),
                None,
            )
    if sidx is None:
        print("Subtask not found.")
        return
    sub = task["subtasks"][sidx]
    sub["checked"] = not sub.get("checked", False)
    print("Subtask toggled.")


def search_tasks(data):
    query = input("Enter search keyword: ").strip().lower()
    results = []
    for board, tasks in data["boards"].items():
        for task in tasks:
            task_match = (query in task["title"].lower()) or (
                query in task.get("description", "").lower()
            )
            matched_subs = [
                s for s in task.get("subtasks", []) if query in s["title"].lower()
            ]
            if task_match:
                results.append((board, task, None))
            elif matched_subs:
                results.append((board, task, matched_subs))
    if not results:
        print("No matches found.")
        return
    print(f"Search Results for '{query}'")
    for i, (board, task, subs) in enumerate(results, 1):
        if subs is None:
            _print_task(task, i, board)
        else:
            _print_task(task, i, board, show_subtasks=False)
            print(" Matched subtasks:")
            for j, sub in enumerate(subs, 1):
                status = "[x]" if sub.get("checked") else "[ ]"
                due_disp = format_due_date(sub.get("due"))
                prio_col = sub.get("priority", "Medium")
                prio_text = f"{COLOR_MAP.get(prio_col, '')}{prio_col}{COLOR_RESET}"
                title_str = (
                    f"{STRIKE}{sub['title']}{COLOR_RESET}"
                    if sub.get("checked")
                    else sub["title"]
                )
                print(f"  {j}. {status} {prio_text} {title_str} | Due: {due_disp}")


def filter_tasks(data):
    print("Filter options: priority / due / checked")
    field = input("Filter field: ").strip().lower()
    value = input("Filter value: ").strip()
    value_cap = value.capitalize()
    results = []
    for board, tasks in data["boards"].items():
        for task in tasks:
            matched = False
            if field == "priority":
                matched = task.get("priority", "").lower() == value.lower()
            elif field == "due":
                task_due = parse_due_date(task.get("due"))
                filter_due = parse_due_date(value_cap)
                matched = (
                    task_due and filter_due and task_due.date() == filter_due.date()
                )
            elif field == "checked":
                expected = value.lower() in ("yes", "true", "1", "y", "done")
                matched = task.get("checked", False) == expected
            if matched:
                results.append((board, task, None))
            else:
                if field == "checked":
                    filtered_subs = [
                        s
                        for s in task.get("subtasks", [])
                        if s.get("checked", False)
                        == (value.lower() in ("yes", "true", "1", "y", "done"))
                    ]
                    if filtered_subs:
                        results.append((board, task, filtered_subs))
    if not results:
        print("No matching tasks.")
        return
    print(f"Filter results ({field} = {value}):")
    for i, (board, task, subs) in enumerate(results, 1):
        if subs is None:
            _print_task(task, i, board)
        else:
            _print_task(task, i, board, show_subtasks=False)
            print(" Matching subtasks:")
            for j, sub in enumerate(subs, 1):
                status = "[x]" if sub.get("checked") else "[ ]"
                due_disp = format_due_date(sub.get("due"))
                prio = sub.get("priority", "Medium")
                prio_text = f"{COLOR_MAP.get(prio, '')}{prio}{COLOR_RESET}"
                title_str = (
                    f"{STRIKE}{sub['title']}{COLOR_RESET}"
                    if sub.get("checked")
                    else sub["title"]
                )
                print(f"  {j}. {status} {prio_text} {title_str} | Due: {due_disp}")


def stats(data):
    total = done = overdue = 0
    now = datetime.now()
    for board, tasks in data["boards"].items():
        for task in tasks:
            total += 1
            if task.get("checked"):
                done += 1
            else:
                due = parse_due_date(task.get("due"))
                if due and due < now:
                    overdue += 1
            for sub in task.get("subtasks", []):
                total += 1
                if sub.get("checked"):
                    done += 1
                else:
                    sub_due = parse_due_date(sub.get("due"))
                    if sub_due and sub_due < now:
                        overdue += 1
    pending = total - done
    print(f"--- Task Statistics ---")
    print(f"Total tasks (incl. subtasks): {total}")
    print(f"Completed tasks: {done}")
    print(f"Overdue tasks: {overdue}")
    print(f"Pending tasks: {pending}")


def help_menu(*_):
    print("""
--- Commands ---
add_board       : Add a board
list_boards     : List boards
switch_board    : Switch active board
delete_board    : Delete a board
add_task        : Add a task with optional subtasks, due dates, priorities, descriptions
quick_add       : Quick-add task: title|desc|due|priority|subtasks
delete_task     : Delete a task or subtask
edit_task       : Edit task and subtasks including due dates/priorities/descriptions
move_task       : Move tasks across boards
list_tasks      : List all tasks in current board
timeline        : Show all tasks sorted by due date across boards
check_task      : Mark task done (optionally all subtasks)
uncheck_task    : Mark task undone (optionally all subtasks)
subtask_toggle  : Toggle a subtask's completion
search_tasks    : Search tasks and subtasks by keyword
filter_tasks    : Filter tasks/subtasks by priority/due/checked
stats           : Show task stats
help/h          : Show help menu
quit/exit      : Exit program
----------------
""")


COMMANDS = {
    "add_board": add_board,
    "list_boards": list_boards,
    "switch_board": switch_board,
    "delete_board": delete_board,
    "add_task": add_task,
    "quick_add": quick_add,
    "delete_task": delete_task,
    "edit_task": edit_task,
    "move_task": move_task,
    "list_tasks": list_tasks,
    "timeline": timeline_view,
    "check_task": lambda d: check_uncheck_task(d, True),
    "uncheck_task": lambda d: check_uncheck_task(d, False),
    "subtask_toggle": subtask_toggle,
    "search_tasks": search_tasks,
    "filter_tasks": filter_tasks,
    "stats": stats,
    "help": help_menu,
    "h": help_menu,
    "quit": None,
    "exit": None,
}


def fuzzy_command(cmd):
    if cmd in COMMANDS:
        return cmd
    matches = get_close_matches(cmd, list(COMMANDS.keys()), n=1, cutoff=0.7)
    if matches:
        print(f"Assuming '{matches[0]}' command")
        return matches[0]
    return None


def main():
    data = load_data()
    notify_due_tasks(data)
    print("Welcome to Task Manager! Type 'help' or 'h' for commands.\n")
    while True:
        inp = input(f"({data['active_board']}) ➔ ").strip().lower()
        if not inp:
            continue
        cmd = fuzzy_command(inp)
        if cmd is None:
            print("Unknown command. Type 'help' or 'h' for the list of commands.")
            continue
        if cmd in ("quit", "exit"):
            save_data(data)
            print("Goodbye!")
            break
        func = COMMANDS.get(cmd)
        if func:
            func(data)
            save_data(data)


if __name__ == "__main__":
    main()
