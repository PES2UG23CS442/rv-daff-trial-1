#!/usr/bin/env python3
"""
RV-DAFF Results Visualizer
===========================
Visualizes fuzzing results from JSON files.
"""

import json
import sys
from pathlib import Path
from colorama import Fore, Style, init

init(autoreset=True)


def load_results(json_file: str) -> dict:
    """Load results from JSON file."""
    with open(json_file, 'r') as f:
        return json.load(f)


def print_summary(results: list):
    """Print summary statistics."""
    print(Fore.CYAN + "\n" + "="*70)
    print(Fore.CYAN + "  RV-DAFF RESULTS SUMMARY")
    print(Fore.CYAN + "="*70 + "\n")
    
    total = len(results)
    safe = sum(1 for r in results if r.get('safe', True))
    unsafe = total - safe
    
    print(f"{Fore.WHITE}Total Evaluations: {Fore.YELLOW}{total}")
    print(f"{Fore.WHITE}Safe Navigation:   {Fore.GREEN}{safe} ({100*safe/total:.1f}%)")
    print(f"{Fore.WHITE}Safety Violations: {Fore.RED}{unsafe} ({100*unsafe/total:.1f}%)")
    
    # Statistics
    distances = [r['min_distance'] for r in results]
    fitnesses = [r['fitness'] for r in results]
    
    print(f"\n{Fore.CYAN}Distance Statistics:")
    print(f"  Min:  {Fore.RED}{min(distances):.3f}m")
    print(f"  Max:  {Fore.GREEN}{max(distances):.3f}m")
    print(f"  Avg:  {Fore.YELLOW}{sum(distances)/len(distances):.3f}m")
    
    print(f"\n{Fore.CYAN}Fitness Statistics:")
    print(f"  Min:  {min(fitnesses):.2f}")
    print(f"  Max:  {max(fitnesses):.2f}")
    print(f"  Avg:  {sum(fitnesses)/len(fitnesses):.2f}")


def print_detailed_results(results: list):
    """Print detailed results for each evaluation."""
    print(Fore.CYAN + "\n" + "="*70)
    print(Fore.CYAN + "  DETAILED EVALUATION RESULTS")
    print(Fore.CYAN + "="*70 + "\n")
    
    for i, r in enumerate(results, 1):
        genome = r['genome']
        min_dist = r['min_distance']
        fitness = r['fitness']
        safe = r.get('safe', True)
        
        status_color = Fore.GREEN if safe else Fore.RED
        status_text = "SAFE" if safe else "VIOLATION"
        
        print(f"{Fore.YELLOW}Evaluation {i}:")
        print(f"  Obstacles: {len(genome)}")
        for j, obs in enumerate(genome, 1):
            print(f"    {j}. Position: ({obs['x']:6.2f}, {obs['y']:6.2f}), Size: {obs['size']:.2f}m")
        print(f"  Min Distance: {Fore.CYAN}{min_dist:.3f}m")
        print(f"  Fitness:      {Fore.MAGENTA}{fitness:.2f}")
        print(f"  Status:       {status_color}{status_text}")
        print()


def print_failure_scenarios(results: list):
    """Print only the failure scenarios."""
    failures = [r for r in results if not r.get('safe', True)]
    
    if not failures:
        print(Fore.GREEN + "\n✓ No safety violations found!")
        return
    
    print(Fore.RED + "\n" + "="*70)
    print(Fore.RED + "  FAILURE SCENARIOS (Safety Violations)")
    print(Fore.RED + "="*70 + "\n")
    
    for i, r in enumerate(failures, 1):
        genome = r['genome']
        min_dist = r['min_distance']
        fitness = r['fitness']
        
        print(f"{Fore.RED}Failure {i}:")
        print(f"  {Fore.WHITE}Critical Distance: {Fore.RED}{min_dist:.3f}m {Fore.WHITE}(< 0.25m threshold)")
        print(f"  {Fore.WHITE}Fitness Score:     {Fore.MAGENTA}{fitness:.2f}")
        print(f"  {Fore.WHITE}Obstacle Configuration:")
        for j, obs in enumerate(genome, 1):
            print(f"    {j}. x={obs['x']:6.2f}m, y={obs['y']:6.2f}m, size={obs['size']:.2f}m")
        print()


def visualize_ascii_map(results: list, width: int = 60, height: int = 20):
    """Create ASCII visualization of obstacle positions."""
    print(Fore.CYAN + "\n" + "="*70)
    print(Fore.CYAN + "  OBSTACLE POSITION MAP")
    print(Fore.CYAN + "="*70 + "\n")
    
    # Find bounds
    all_obs = []
    for r in results:
        all_obs.extend(r['genome'])
    
    if not all_obs:
        return
    
    xs = [o['x'] for o in all_obs]
    ys = [o['y'] for o in all_obs]
    
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    
    # Create grid
    grid = [[' ' for _ in range(width)] for _ in range(height)]
    
    # Mark robot start (center)
    cx, cy = width // 2, height // 2
    grid[cy][cx] = '🤖'
    
    # Plot obstacles
    for r in results:
        safe = r.get('safe', True)
        color = Fore.GREEN if safe else Fore.RED
        marker = '●' if safe else '✖'
        
        for obs in r['genome']:
            # Scale to grid
            x = int((obs['x'] - min_x) / (max_x - min_x + 0.01) * (width - 1))
            y = int((obs['y'] - min_y) / (max_y - min_y + 0.01) * (height - 1))
            
            if 0 <= x < width and 0 <= y < height:
                if grid[y][x] == ' ':
                    grid[y][x] = f"{color}{marker}{Style.RESET_ALL}"
    
    # Print grid
    print("  " + "─" * width)
    for row in grid:
        print("  " + "".join(str(cell) if isinstance(cell, str) and len(str(cell)) > 1 else cell for cell in row))
    print("  " + "─" * width)
    print(f"\n  Legend: 🤖 = Robot Start  {Fore.GREEN}● = Safe Obstacles{Style.RESET_ALL}  {Fore.RED}✖ = Unsafe Obstacles{Style.RESET_ALL}")
    print(f"  X-axis: {min_x:.1f}m to {max_x:.1f}m")
    print(f"  Y-axis: {min_y:.1f}m to {max_y:.1f}m\n")


def main():
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <results.json>")
        print(f"\nExample:")
        print(f"  {sys.argv[0]} results/demo_results.json")
        sys.exit(1)
    
    json_file = sys.argv[1]
    
    if not Path(json_file).exists():
        print(f"{Fore.RED}Error: File not found: {json_file}")
        sys.exit(1)
    
    print(Fore.CYAN + "\n" + "="*70)
    print(Fore.CYAN + "  RV-DAFF FUZZING RESULTS ANALYZER")
    print(Fore.CYAN + "="*70)
    print(f"\n{Fore.WHITE}Loading: {Fore.YELLOW}{json_file}")
    
    results = load_results(json_file)
    
    print_summary(results)
    visualize_ascii_map(results)
    print_failure_scenarios(results)
    print_detailed_results(results)
    
    print(Fore.CYAN + "="*70)
    print(Fore.GREEN + "  Analysis Complete!")
    print(Fore.CYAN + "="*70 + "\n")


if __name__ == '__main__':
    main()
