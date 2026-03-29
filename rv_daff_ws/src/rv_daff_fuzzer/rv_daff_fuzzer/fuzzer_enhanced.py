"""
RV-DAFF Fuzzer Node with Live Dashboard
========================================
Enhanced genetic algorithm fuzzer with real-time monitoring dashboard.

Dashboard shows: [Gen # | Pop # | Min_Dist | Result | Fitness]
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Float32
from deap import base, creator, tools, algorithms
import numpy as np
import random
import json
import os
import time
from datetime import datetime
from colorama import Fore, Back, Style, init

# Initialize colorama for colored output
init(autoreset=True)


class LiveDashboard:
    """Real-time console dashboard for GA evolution monitoring."""
    
    def __init__(self):
        self.start_time = time.time()
        self.evaluations = []
        
    def print_header(self):
        """Print dashboard header."""
        print("\n" + "="*90)
        print(f"{Fore.CYAN}{Style.BRIGHT}🎯 RV-DAFF LIVE DASHBOARD{Style.RESET_ALL}")
        print("="*90)
        header = f"{'Gen':>4} | {'Ind':>3} | {'Min_Dist':>8} | {'Result':>12} | {'Fitness':>8} | {'Time':>6}"
        print(f"{Fore.YELLOW}{header}{Style.RESET_ALL}")
        print("-"*90)
    
    def print_status(self, gen, ind, min_dist, result, fitness, elapsed_time):
        """
        Print live status update.
        
        Args:
            gen: Generation number
            ind: Individual number in population
            min_dist: Minimum distance to obstacle
            result: 'PASS', 'FAIL', 'COLLISION', or 'GOAL'
            fitness: Fitness value
            elapsed_time: Evaluation time in seconds
        """
        # Color coding based on result
        if result == "COLLISION":
            result_colored = f"{Fore.RED}{Style.BRIGHT}{result}{Style.RESET_ALL}"
        elif result == "GOAL":
            result_colored = f"{Fore.GREEN}{result}{Style.RESET_ALL}"
        elif result == "FAIL":
            result_colored = f"{Fore.YELLOW}{result}{Style.RESET_ALL}"
        else:
            result_colored = f"{Fore.CYAN}{result}{Style.RESET_ALL}"
        
        # Fitness color (higher = more red/dangerous)
        if fitness > 10.0:
            fitness_colored = f"{Fore.RED}{fitness:8.4f}{Style.RESET_ALL}"
        elif fitness > 5.0:
            fitness_colored = f"{Fore.YELLOW}{fitness:8.4f}{Style.RESET_ALL}"
        else:
            fitness_colored = f"{Fore.WHITE}{fitness:8.4f}{Style.RESET_ALL}"
        
        line = f"{gen:4d} | {ind:3d} | {min_dist:8.3f} | {result_colored:>12} | {fitness_colored} | {elapsed_time:5.2f}s"
        print(line)
        
        # Store evaluation data
        self.evaluations.append({
            'gen': gen,
            'ind': ind,
            'min_dist': min_dist,
            'result': result,
            'fitness': fitness,
            'time': elapsed_time
        })
    
    def print_generation_summary(self, gen, stats):
        """Print summary after each generation."""
        print("-"*90)
        summary = (f"{Fore.MAGENTA}Gen {gen} Summary: "
                  f"Avg={stats['avg']:.3f} | "
                  f"Max={stats['max']:.3f} | "
                  f"Min={stats['min']:.3f} | "
                  f"Std={stats['std']:.3f}{Style.RESET_ALL}")
        print(summary)
        print("-"*90)
    
    def print_final_summary(self, hof, total_time):
        """Print final evolution summary."""
        print("\n" + "="*90)
        print(f"{Fore.GREEN}{Style.BRIGHT}🏆 EVOLUTION COMPLETE{Style.RESET_ALL}")
        print("="*90)
        print(f"Total Runtime: {total_time/60:.2f} minutes")
        print(f"Total Evaluations: {len(self.evaluations)}")
        print(f"\nTop 3 Adversarial Scenarios:")
        for i, ind in enumerate(hof[:3], 1):
            print(f"  {i}. Fitness={ind.fitness.values[0]:.4f} | "
                  f"Obstacles: ({ind[0]:.2f}, {ind[1]:.2f}), ({ind[2]:.2f}, {ind[3]:.2f})")
        print("="*90 + "\n")


class RVDAFFFuzzerEnhanced(Node):
    """Enhanced GA Fuzzer with live dashboard and full integration."""
    
    def __init__(self):
        super().__init__('rv_daff_fuzzer_enhanced')
        
        self.get_logger().info("Initializing Enhanced RV-DAFF Fuzzer with Live Dashboard...")
        
        # GA Parameters
        self.POPULATION_SIZE = 10
        self.GENERATIONS = 5
        self.CXPB = 0.7
        self.MUTPB = 0.3
        self.EVALUATION_TIME = 30.0  # seconds per evaluation
        
        # Genome bounds
        self.BOUNDS = {
            'x_min': -2.0, 'x_max': 4.0,
            'y_min': -2.0, 'y_max': 4.0
        }
        
        # Subscribers for monitor feedback
        self.min_distance_sub = self.create_subscription(
            Float32, '/min_distance', self.min_distance_callback, 10
        )
        self.violation_sub = self.create_subscription(
            Bool, '/safety_violation', self.violation_callback, 10
        )
        self.goal_reached_sub = self.create_subscription(
            Bool, '/goal_reached', self.goal_callback, 10
        )
        
        # Current evaluation state
        self.current_min_distance = float('inf')
        self.current_violation = False
        self.current_goal_reached = False
        
        # Dashboard
        self.dashboard = LiveDashboard()
        
        # Results storage
        self.all_results = []
        
        # Setup DEAP
        self.setup_deap()
        
        self.get_logger().info("✅ Enhanced Fuzzer Ready with Live Dashboard")
        self.get_logger().info(f"Population: {self.POPULATION_SIZE} | Generations: {self.GENERATIONS}")
        self.get_logger().info(f"Evaluation Time: {self.EVALUATION_TIME}s per run")
    
    def min_distance_callback(self, msg):
        """Update minimum distance from monitor."""
        if msg.data < self.current_min_distance:
            self.current_min_distance = msg.data
    
    def violation_callback(self, msg):
        """Update violation status from monitor."""
        self.current_violation = msg.data
    
    def goal_callback(self, msg):
        """Update goal reached status from monitor."""
        self.current_goal_reached = msg.data
    
    def setup_deap(self):
        """Initialize DEAP genetic algorithm components."""
        if not hasattr(creator, "FitnessMax"):
            creator.create("FitnessMax", base.Fitness, weights=(1.0,))
        if not hasattr(creator, "Individual"):
            creator.create("Individual", list, fitness=creator.FitnessMax)
        
        self.toolbox = base.Toolbox()
        
        # Genome: [x1, y1, x2, y2]
        self.toolbox.register("attr_x", random.uniform, 
                             self.BOUNDS['x_min'], self.BOUNDS['x_max'])
        self.toolbox.register("attr_y", random.uniform,
                             self.BOUNDS['y_min'], self.BOUNDS['y_max'])
        
        self.toolbox.register("individual", tools.initCycle, creator.Individual,
                             (self.toolbox.attr_x, self.toolbox.attr_y,
                              self.toolbox.attr_x, self.toolbox.attr_y), n=1)
        
        self.toolbox.register("population", tools.initRepeat, list, 
                             self.toolbox.individual)
        
        # Genetic operators
        self.toolbox.register("mate", tools.cxTwoPoint)
        self.toolbox.register("mutate", tools.mutGaussian, mu=0, sigma=0.5, indpb=0.2)
        self.toolbox.register("select", tools.selTournament, tournsize=3)
        self.toolbox.register("evaluate", self.evaluate_genome)
    
    def evaluate_genome(self, genome, gen_num=0, ind_num=0):
        """
        Evaluate a single genome with full monitoring.
        
        In full implementation:
        1. Send genome to Bridge
        2. Bridge spawns obstacles in Gazebo
        3. Start robot navigation
        4. Monitor collects data for T seconds
        5. Return fitness based on monitor output
        
        For MVP testing: Returns simulated fitness with dashboard logging.
        """
        eval_start_time = time.time()
        
        # Reset evaluation state
        self.current_min_distance = float('inf')
        self.current_violation = False
        self.current_goal_reached = False
        
        # Extract obstacle positions
        x1, y1, x2, y2 = genome
        
        # SIMULATED EVALUATION (Replace with real Gazebo + Monitor integration)
        # In real version, this would:
        # 1. Call bridge to spawn obstacles
        # 2. Wait for EVALUATION_TIME seconds
        # 3. Collect results from monitor
        
        # Simulated physics
        time.sleep(0.1)  # Simulate evaluation delay
        
        # Simulated min distance calculation
        goal = np.array([3.0, 3.0])
        obs1 = np.array([x1, y1])
        obs2 = np.array([x2, y2])
        
        # Distance from origin (robot start) to obstacles
        dist1 = np.linalg.norm(obs1)
        dist2 = np.linalg.norm(obs2)
        
        # Simulate min distance (closer obstacles = smaller min_dist)
        simulated_min_dist = min(dist1, dist2) * 0.3 + np.random.uniform(0.1, 0.5)
        self.current_min_distance = simulated_min_dist
        
        # Determine result
        if simulated_min_dist < 0.25:
            result = "COLLISION"
            self.current_violation = True
        elif simulated_min_dist < 0.5:
            result = "FAIL"
        else:
            result = "PASS"
        
        # Check if path is blocked (goal unreachable)
        if dist1 < 2.0 and dist2 < 2.0:
            self.current_goal_reached = False
        else:
            self.current_goal_reached = np.random.random() > 0.3
            if self.current_goal_reached:
                result = "GOAL"
        
        # Calculate fitness (higher = more adversarial)
        epsilon = 0.01
        fitness = 1.0 / (simulated_min_dist + epsilon)
        
        # Bonus for collisions (what we want to find)
        if self.current_violation:
            fitness *= 2.0
        
        # Penalty if goal reached (want failure scenarios)
        if self.current_goal_reached:
            fitness *= 0.5
        
        # Bonus for obstacles in path
        path_fitness = 0.0
        for t in np.linspace(0, 1, 10):
            point = t * goal
            if np.linalg.norm(point - obs1) < 1.0:
                path_fitness += 0.5
            if np.linalg.norm(point - obs2) < 1.0:
                path_fitness += 0.5
        
        fitness += path_fitness
        
        eval_time = time.time() - eval_start_time
        
        # LIVE DASHBOARD UPDATE
        self.dashboard.print_status(
            gen=gen_num,
            ind=ind_num,
            min_dist=self.current_min_distance,
            result=result,
            fitness=fitness,
            elapsed_time=eval_time
        )
        
        # Store result
        self.all_results.append({
            'genome': list(genome),
            'fitness': fitness,
            'min_distance': self.current_min_distance,
            'violation': self.current_violation,
            'goal_reached': self.current_goal_reached,
            'result': result
        })
        
        return (fitness,)
    
    def run_evolution(self):
        """Execute GA with live dashboard monitoring."""
        self.get_logger().info("\n🚀 Starting Evolution with Live Monitoring...")
        
        # Print dashboard header
        self.dashboard.print_header()
        
        # Create initial population
        population = self.toolbox.population(n=self.POPULATION_SIZE)
        
        # Hall of fame
        hof = tools.HallOfFame(3)
        
        # Statistics
        stats = tools.Statistics(lambda ind: ind.fitness.values)
        stats.register("avg", np.mean)
        stats.register("std", np.std)
        stats.register("min", np.min)
        stats.register("max", np.max)
        
        # Custom evolution loop with dashboard
        logbook = tools.Logbook()
        logbook.header = ['gen', 'nevals'] + stats.fields
        
        start_time = time.time()
        
        # Evaluate initial population
        gen = 0
        for ind_num, ind in enumerate(population, 1):
            ind.fitness.values = self.evaluate_genome(ind, gen_num=gen, ind_num=ind_num)
        
        hof.update(population)
        record = stats.compile(population)
        logbook.record(gen=gen, nevals=len(population), **record)
        self.dashboard.print_generation_summary(gen, record)
        
        # Evolution loop
        for gen in range(1, self.GENERATIONS + 1):
            # Select next generation
            offspring = self.toolbox.select(population, len(population))
            offspring = list(map(self.toolbox.clone, offspring))
            
            # Apply crossover
            for child1, child2 in zip(offspring[::2], offspring[1::2]):
                if random.random() < self.CXPB:
                    self.toolbox.mate(child1, child2)
                    del child1.fitness.values
                    del child2.fitness.values
            
            # Apply mutation
            for mutant in offspring:
                if random.random() < self.MUTPB:
                    self.toolbox.mutate(mutant)
                    del mutant.fitness.values
            
            # Evaluate individuals with invalid fitness
            invalid_ind = [ind for ind in offspring if not ind.fitness.valid]
            for ind_num, ind in enumerate(invalid_ind, 1):
                ind.fitness.values = self.evaluate_genome(ind, gen_num=gen, ind_num=ind_num)
            
            # Update population
            population[:] = offspring
            hof.update(population)
            
            # Record statistics
            record = stats.compile(population)
            logbook.record(gen=gen, nevals=len(invalid_ind), **record)
            self.dashboard.print_generation_summary(gen, record)
        
        total_time = time.time() - start_time
        self.dashboard.print_final_summary(hof, total_time)
        
        # Save results
        self.save_results(hof, logbook)
        
        return hof, logbook
    
    def save_results(self, hof, logbook):
        """Save evolution results with enhanced data."""
        results_dir = "/home/pes2ug23cs442/rv-daff-nshell/results"
        os.makedirs(results_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = os.path.join(results_dir, f"fuzzing_results_{timestamp}.json")
        
        results = {
            'timestamp': timestamp,
            'parameters': {
                'population_size': self.POPULATION_SIZE,
                'generations': self.GENERATIONS,
                'evaluation_time': self.EVALUATION_TIME,
                'cxpb': self.CXPB,
                'mutpb': self.MUTPB
            },
            'best_genomes': [
                {
                    'genome': list(ind),
                    'fitness': ind.fitness.values[0],
                    'obstacles': f"({ind[0]:.2f}, {ind[1]:.2f}), ({ind[2]:.2f}, {ind[3]:.2f})"
                }
                for ind in hof
            ],
            'statistics': [
                {
                    'generation': record['gen'],
                    'evaluations': record['nevals'],
                    'avg_fitness': record['avg'],
                    'max_fitness': record['max'],
                    'min_fitness': record['min'],
                    'std_fitness': record['std']
                }
                for record in logbook
            ],
            'all_evaluations': self.dashboard.evaluations,
            'failure_scenarios': [
                r for r in self.all_results 
                if r['violation'] or r['result'] == 'COLLISION'
            ]
        }
        
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        self.get_logger().info(f"\n Results saved: {results_file}")
        self.get_logger().info(f" Total failures found: {len(results['failure_scenarios'])}")


def main(args=None):
    rclpy.init(args=args)
    fuzzer = RVDAFFFuzzerEnhanced()
    
    try:
        # Run the genetic algorithm with live dashboard
        hof, logbook = fuzzer.run_evolution()
        
    except KeyboardInterrupt:
        fuzzer.get_logger().info("\n Interrupted by user")
    finally:
        fuzzer.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
