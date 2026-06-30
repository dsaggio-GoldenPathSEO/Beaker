#!/usr/bin/env python
"""
Golden Path SEO - Local CLI
All CRUD operations run locally. Zero tokens. Zero API calls.

Usage:
  python cli.py client add "Business Name" --city Kent --state OH --status lead
  python cli.py client list [--status active] [--search "bakery"]
  python cli.py client get 1
  python cli.py client update 1 --status active --notes "Signed contract"
  python cli.py contact add 1 "Jane Doe" --role "Manager" --email jane@example.com
  python cli.py contact list 1
  python cli.py project add 1 "SEO Audit" --status planned --fee 500
  python cli.py project list [--client 1] [--status active]
  python cli.py task add 1 "Update GBP" --priority high --due 2026-06-15
  python cli.py task list [--client 1] [--status todo]
  python cli.py task done 1
  python cli.py report add 1 "Monthly SEO Report" --type monthly --summary "June results"
  python cli.py report list [--client 1] [--type monthly]
  python cli.py stats
  python cli.py activity [--client 1] [--limit 10]
"""

import sys
import os
import json
from pathlib import Path

# Ensure we can import db.py from sibling scripts dir
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
from db import *


def parse_args(argv):
    """Simple arg parser that handles --key value and positional args."""
    positional = []
    flags = {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            key = a[2:]
            # Check for --no-prefix style boolean flags
            if key.startswith("no-"):
                flags[key[3:]] = False
                i += 1
            elif i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                flags[key] = argv[i + 1]
                i += 2
            else:
                flags[key] = True
                i += 1
        else:
            positional.append(a)
            i += 1
    return positional, flags


def cmd_client_add(pos, flags):
    if not pos:
        print("Usage: cli.py client add <business_name> [--key value...]")
        return
    kwargs = {k.replace("-", "_"): v for k, v in flags.items()}
    cid = add_client(pos[0], **kwargs)
    print(f"Client added: id={cid}")


def cmd_client_list(pos, flags):
    status = flags.get("status")
    search = flags.get("search")
    clients = list_clients(status=status, search=search)
    if not clients:
        print("No clients found.")
        return
    print(f"{'ID':<4} {'Status':<10} {'Created':<12} {'Business Name':<30} {'City':<15} {'Website'}")
    print("-" * 102)
    for c in clients:
        created = c['created_at'][:10] if c['created_at'] else ''
        print(f"{c['id']:<4} [{c['status']:<8}] {created:<12} {c['business_name']:<30} {c['city'] or '':<15} {c['website'] or ''}")


def cmd_client_get(pos, flags):
    if not pos:
        print("Usage: cli.py client get <id|slug>")
        return
    identifier = pos[0]
    client = get_client(client_id=int(identifier)) if identifier.isdigit() else get_client(slug=identifier)
    if not client:
        print(f"Client not found: {identifier}")
        return
    for k, v in client.items():
        print(f"  {k}: {v}")


def cmd_client_update(pos, flags):
    if not pos:
        print("Usage: cli.py client update <id> [--key value...]")
        return
    kwargs = {k.replace("-", "_"): v for k, v in flags.items()}
    update_client(int(pos[0]), **kwargs)
    print(f"Client {pos[0]} updated.")


def cmd_contact_add(pos, flags):
    if len(pos) < 2:
        print("Usage: cli.py contact add <client_id> <name> [--key value...]")
        return
    kwargs = {k.replace("-", "_"): v for k, v in flags.items()}
    cid = add_contact(int(pos[0]), pos[1], **kwargs)
    print(f"Contact added: id={cid}")


def cmd_contact_list(pos, flags):
    if not pos:
        print("Usage: cli.py contact list <client_id>")
        return
    contacts = get_contacts(int(pos[0]))
    if not contacts:
        print("No contacts found.")
        return
    print(f"{'ID':<4} {'Name':<25} {'Role':<20} {'Email':<30} {'Primary'}")
    print("-" * 85)
    for c in contacts:
        primary = "YES" if c['is_primary'] else ""
        print(f"{c['id']:<4} {c['name']:<25} {c['role'] or '':<20} {c['email'] or '':<30} {primary}")


def cmd_project_add(pos, flags):
    if len(pos) < 2:
        print("Usage: cli.py project add <client_id> <name> [--key value...]")
        return
    kwargs = {k.replace("-", "_"): v for k, v in flags.items()}
    pid = add_project(int(pos[0]), pos[1], **kwargs)
    print(f"Project added: id={pid}")


def cmd_project_list(pos, flags):
    client_id = int(flags["client"]) if "client" in flags else None
    status = flags.get("status")
    projects = get_projects(client_id=client_id, status=status)
    if not projects:
        print("No projects found.")
        return
    print(f"{'ID':<4} {'Status':<14} {'Client':<25} {'Project':<30} {'Fee'}")
    print("-" * 85)
    for p in projects:
        print(f"{p['id']:<4} [{p['status']:<12}] {p['business_name']:<25} {p['name']:<30} ${p['fee'] or 0:.0f}")


def cmd_task_add(pos, flags):
    if len(pos) < 2:
        print("Usage: cli.py task add <client_id> <title> [--key value...]")
        return
    kwargs = {k.replace("-", "_"): v for k, v in flags.items()}
    tid = add_task(int(pos[0]), pos[1], **kwargs)
    print(f"Task added: id={tid}")


def cmd_task_list(pos, flags):
    client_id = int(flags["client"]) if "client" in flags else None
    status = flags.get("status")
    tasks = get_tasks(client_id=client_id, status=status)
    if not tasks:
        print("No tasks found.")
        return
    print(f"{'ID':<4} {'Pri':<7} {'Status':<12} {'Client':<25} {'Task':<35} {'Due'}")
    print("-" * 95)
    for t in tasks:
        print(f"{t['id']:<4} {t['priority']:<7} [{t['status']:<10}] {t['business_name']:<25} {t['title']:<35} {t['due_date'] or ''}")


def cmd_task_done(pos, flags):
    if not pos:
        print("Usage: cli.py task done <task_id>")
        return
    complete_task(int(pos[0]))
    print(f"Task {pos[0]} marked done.")


def cmd_report_add(pos, flags):
    if len(pos) < 2:
        print("Usage: cli.py report add <client_id> <title> [--type <type>] [--key value...]")
        return
    kwargs = {k.replace("-", "_"): v for k, v in flags.items()}
    report_type = kwargs.pop("type", "custom")
    rid = add_report(int(pos[0]), pos[1], report_type=report_type, **kwargs)
    print(f"Report added: id={rid}")


def cmd_report_list(pos, flags):
    client_id = int(flags["client"]) if "client" in flags else None
    report_type = flags.get("type")
    reports = get_reports(client_id=client_id, report_type=report_type)
    if not reports:
        print("No reports found.")
        return
    print(f"{'ID':<4} {'Date':<12} {'Type':<12} {'Client':<25} {'Title'}")
    print("-" * 85)
    for r in reports:
        print(f"{r['id']:<4} {r['report_date']:<12} {r['report_type']:<12} {r['business_name'] or '':<25} {r['title']}")


def cmd_stats(pos, flags):
    s = stats()
    print(f"Total Clients:     {s['total_clients']}")
    print(f"Active:            {s['active_clients']}")
    print(f"Leads:             {s['leads']}")
    print(f"Open Tasks:        {s['open_tasks']}")
    print(f"Active Projects:   {s['active_projects']}")
    print(f"Total Reports:     {s['total_reports']}")


def cmd_activity(pos, flags):
    client_id = int(flags["client"]) if "client" in flags else None
    limit = int(flags.get("limit", 20))
    items = get_activity(client_id=client_id, limit=limit)
    if not items:
        print("No activity yet.")
        return
    for a in items:
        print(f"  {a['created_at']} | {a['action']:<20} | {a['business_name']}")


COMMANDS = {
    ("client", "add"): cmd_client_add,
    ("client", "list"): cmd_client_list,
    ("client", "get"): cmd_client_get,
    ("client", "update"): cmd_client_update,
    ("contact", "add"): cmd_contact_add,
    ("contact", "list"): cmd_contact_list,
    ("project", "add"): cmd_project_add,
    ("project", "list"): cmd_project_list,
    ("task", "add"): cmd_task_add,
    ("task", "list"): cmd_task_list,
    ("task", "done"): cmd_task_done,
    ("report", "add"): cmd_report_add,
    ("report", "list"): cmd_report_list,
    ("stats",): cmd_stats,
    ("activity",): cmd_activity,
}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    init()  # ensure DB exists
    args = sys.argv[1:]

    # Try to match command hierarchy
    for keys, handler in COMMANDS.items():
        if list(args[:len(keys)]) == list(keys):
            rest = args[len(keys):]
            pos, flags = parse_args(rest)
            handler(pos, flags)
            return

    print(f"Unknown command: {' '.join(args)}")
    print(__doc__)


if __name__ == "__main__":
    main()
