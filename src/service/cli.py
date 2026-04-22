# platform/cli.py
import argparse
import requests
import sys
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

API_URL = "http://localhost:8000"
API_KEY = "dev_key_2026"
console = Console()

def lookup(code, locale=None):
    url = f"{API_URL}/dtc/{code}"
    params = {"locale": locale} if locale else {}
    headers = {"X-API-Key": API_KEY}
    
    try:
        response = requests.get(url, params=params, headers=headers)
        if response.status_code == 404:
            console.print(f"[bold red]Error:[/bold red] Code {code} not found.")
            return
        
        data = response.json()
        
        # Display Header
        header_text = f"[bold yellow]{data['code']}[/bold yellow] | {data['standard']} | {data['type'].title()}"
        severity_color = "red" if data['severity'] in ['high', 'critical'] else "green"
        header_text += f" | System: [cyan]{data['system']}[/cyan] | Severity: [{severity_color}]{data['severity'].upper()}[/{severity_color}]"
        
        console.print(Panel(header_text, border_style="blue"))

        # Display Definitions
        for i, definition in enumerate(data['definitions']):
            mfr = definition['manufacturer'] or "Generic"
            title = f"Definition {i+1} ({mfr}) - {definition['locale']}"
            
            content = f"[bold white]{definition['description']}[/bold white]\n"
            content += f"[dim]Source: {definition['source']}[/dim]"
            
            if definition['causes']:
                content += "\n\n[bold green]Possible Causes:[/bold green]"
                for cause in definition['causes']:
                    content += f"\n • {cause['name']}"
            
            if definition['symptoms']:
                content += "\n\n[bold magenta]Symptoms:[/bold magenta]"
                for symptom in definition['symptoms']:
                    content += f"\n • {symptom}"

            if definition['fixes']:
                content += "\n\n[bold blue]Recommended Fixes:[/bold blue]"
                for fix in definition['fixes']:
                    content += f"\n • {fix}"
            
            console.print(Panel(content, title=title, border_style="dim"))

    except requests.exceptions.ConnectionError:
        console.print("[bold red]Error:[/bold red] Could not connect to API at localhost:8000. Is the server running?")

def search(query, locale=None):
    url = f"{API_URL}/search"
    params = {"q": query, "locale": locale}
    headers = {"X-API-Key": API_KEY}
    
    try:
        response = requests.get(url, params=params, headers=headers)
        data = response.json()
        results = data.get('results', [])
        suggestion = data.get('suggestion')
        
        if not results:
            console.print("[yellow]No results found.[/yellow]")
            if suggestion:
                console.print(f"Did you mean: [bold cyan]{suggestion}[/bold cyan]?")
            return

        if suggestion:
            console.print(f"[dim]Hint: Did you mean [bold cyan]{suggestion}[/bold cyan]?[/dim]")

        table = Table(title=f"Search Results for '{query}'")
        table.add_column("Code", style="yellow")
        table.add_column("Mfr", style="cyan")
        table.add_column("Description")
        table.add_column("Score", justify="right")

        for res in results:
            score = f"{float(res.get('rank', 0) * 0.7 + res.get('sim', 0) * 0.3):.2f}"
            table.add_row(
                res['code'], 
                res['manufacturer'] or "-", 
                res['description'][:100] + "..." if len(res['description']) > 100 else res['description'],
                score
            )
        
        console.print(table)

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")

def trends(limit=10):
    url = f"{API_URL}/trends"
    params = {"limit": limit}
    headers = {"X-API-Key": API_KEY}
    
    try:
        response = requests.get(url, params=params, headers=headers)
        results = response.json()
        
        if not results:
            console.print("[yellow]No trend data available yet.[/yellow]")
            return

        table = Table(title="Diagnostic Trends (Last 7 Days)")
        table.add_column("Rank", justify="center")
        table.add_column("Code", style="bold yellow")
        table.add_column("Hits", justify="right", style="green")

        for i, res in enumerate(results):
            table.add_row(str(i+1), res['code'], str(res['hit_count']))
        
        console.print(table)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")

def main():
    parser = argparse.ArgumentParser(description="DTC Diagnostic Platform CLI")
    subparsers = parser.add_subparsers(dest="command")

    # Lookup command
    lookup_parser = subparsers.add_parser("lookup", help="Lookup a specific DTC code")
    lookup_parser.add_argument("code", help="DTC code (e.g., P0101)")
    lookup_parser.add_argument("--locale", help="Filter by locale (e.g., pt-BR)")

    # Search command
    search_parser = subparsers.add_parser("search", help="Search DTC descriptions")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument("--locale", help="Filter by locale")

    # Trends command
    trends_parser = subparsers.add_parser("trends", help="Show trending DTC codes")
    trends_parser.add_argument("--limit", type=int, default=10, help="Number of trends to show")

    args = parser.parse_args()

    if args.command == "lookup":
        lookup(args.code, args.locale)
    elif args.command == "search":
        search(args.query, args.locale)
    elif args.command == "trends":
        trends(args.limit)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
