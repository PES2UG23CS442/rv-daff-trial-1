"""
RV-DAFF Fuzzer Node: Genetic Algorithm for Adversarial Scenario Generation
==========================================================================
Uses DEAP to evolve adversarial obstacle configurations.

GA Parameters (MVP):
- Population: 10
- Generations: 5
- Genome: [x1, y1, x2, y2] - positions of 2 obstacles
"""

import rclpy
from rclpy.node import Node
from deap import base, creator, tools, algorithms
import numpy as np
import random
import json
import os
from datetime import datetime


class RVDAFFFuzzer(Node):
    """Genetic Algorithm Fuzzer for adversarial environment synthesis."""
    
    def __init__(self):
        super().__init__('rv_daff_fuzzer')
        
        self.get_logger().info("Initializing RV-DAFF Fuzzer Node...")
        
        # GA Parameters
        self.POPULATION_SIZE = 10
        self.GENERATIONS = 5
        self.CXPB = 0.7  # Crossover probability
        self.MUTPB = 0.3  # Mutation probability
        
        # Genome bounds (obstacle positions in meters)
        self.BOUNDS = {
            'x_min': -2.0,
            'x_max': 4.0,
            'y_min': -2.0,
            'y_max': 4.0
        }
        
        # Results storage
        self.results = []
        self.best_genomes = []
        
        # Setup DEAP
        self.setup_deap()
        
        self.get_logger().info("Fuzzer Node Ready")
        self.get_logger().info(f"Population Size: {self.POPULATION_SIZE}")
        self.get_logger().info(f"Generations: {self.GENERATIONS}")
    
    def setup_deap(self):
        """Initialize DEAP genetic algorithm components."""
        # Create fitness class (maximize fitness)
        if not hasattr(creator, "FitnessMax"):
            creator.create("FitnessMax", base.Fitness, weights=(1.0,))
        if not hasattr(creator, "Individual"):
            creator.create("Individual", list, fitness=creator.FitnessMax)
        
        self.toolbox = base.Toolbox()
        
        # Genome: [x1, y1, x2, y2] for 2 obstacles
        self.toolbox.register("attr_x", random.uniform, 
                             self.BOUNDS['x_min'], self.BOUNDS['x_max'])
        self.toolbox.register("attr_y", random.uniform,
                             self.BOUNDS['y_min'], self.BOUNDS['y_max'])
        
        # Individual = [x1, y1, x2, y2]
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
    
    def evaluate_genome(self, genome):
        """
        Evaluate a single genome.
        
        In full implementation, this would:
        1. Spawn obstacles via Bridge
        2. Run robot navigation for T=30s
        3. Collect safety metrics from Monitor
        4. Return fitness value
        
        For now, returns simulated fitness.
        """
        # Extract obstacle positions
        x1, y1, x2, y2 = genome
        
        # Simulated fitness calculation
        # Higher fitness = obstacles placed strategically to cause near-misses
        
        # Distance from origin (robot start)
        dist1 = np.sqrt(x1**2 + y1**2)
        dist2 = np.sqrt(x2**2 + y2**2)
        
        # Prefer obstacles at medium distance (1-3m)
        target_dist = 2.0
        fitness = 1.0 / (1.0 + abs(dist1 - target_dist)) + \
                  1.0 / (1.0 + abs(dist2 - target_dist))
        
        # Bonus for obstacles in path (assuming goal at (3,3))
        goal = np.array([3.0, 3.0])
        obs1 = np.array([x1, y1])
        obs2 = np.array([x2, y2])
        
        # Check if obstacles are near the straight path to goal
        path_fitness = 0.0
        for t in np.linspace(0, 1, 10):
            point = t * goal
            if np.linalg.norm(point - obs1) < 1.0:
                path_fitness += 0.5
            if np.linalg.norm(point - obs2) < 1.0:
                path_fitness += 0.5
        
        fitness += path_fitness
        
        self.get_logger().debug(
            f"Genome [{x1:.2f}, {y1:.2f}, {x2:.2f}, {y2:.2f}] -> Fitness: {fitness:.3f}"
        )
        
        return (fitness,)
    
    def run_evolution(self):
        """Execute the genetic algorithm."""
        self.get_logger().info("\n" + "="*60)
        self.get_logger().info("🧬 Starting Genetic Algorithm Evolution")
        self.get_logger().info("="*60)
        
        # Create initial population
        population = self.toolbox.population(n=self.POPULATION_SIZE)
        
        # Hall of fame to track best individuals
        hof = tools.HallOfFame(3)
        
        # Statistics
        stats = tools.Statistics(lambda ind: ind.fitness.values)
        stats.register("avg", np.mean)
        stats.register("std", np.std)
        stats.register("min", np.min)
        stats.register("max", np.max)
        
        # Run evolution
        self.get_logger().info(f"\nPopulation: {self.POPULATION_SIZE}")
        self.get_logger().info(f"Generations: {self.GENERATIONS}\n")
        
        population, logbook = algorithms.eaSimple(
            population, self.toolbox,
            cxpb=self.CXPB, mutpb=self.MUTPB,
            ngen=self.GENERATIONS,
            stats=stats, halloffame=hof,
            verbose=True
        )
        
        # Save results
        self.save_results(hof, logbook)
        
        return hof, logbook
    
    def save_results(self, hof, logbook):
        """Save evolution results to file."""
        results_dir = "/home/pes2ug23cs442/rv-daff-nshell/results"
        os.makedirs(results_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = os.path.join(results_dir, f"fuzzing_results_{timestamp}.json")
        
        results = {
            'timestamp': timestamp,
            'parameters': {
                'population_size': self.POPULATION_SIZE,
                'generations': self.GENERATIONS,
                'cxpb': self.CXPB,
                'mutpb': self.MUTPB
            },
            'best_genomes': [
                {
                    'genome': list(ind),
                    'fitness': ind.fitness.values[0]
                }
                for ind in hof
            ],
            'statistics': [
                {
                    'generation': record['gen'],
                    'avg_fitness': record['avg'],
                    'max_fitness': record['max'],
                    'min_fitness': record['min'],
                    'std_fitness': record['std']
                }
                for record in logbook
            ]
        }
        
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        self.get_logger().info(f"\n💾 Results saved: {results_file}")
        
        # Print summary
        self.get_logger().info("\n" + "="*60)
        self.get_logger().info("Evolution Summary")
        self.get_logger().info("="*60)
        self.get_logger().info(f"Best Fitness: {hof[0].fitness.values[0]:.4f}")
        self.get_logger().info(f"Best Genome: {[f'{g:.2f}' for g in hof[0]]}")
        self.get_logger().info("\nTop 3 Adversarial Scenarios:")
        for i, ind in enumerate(hof, 1):
            self.get_logger().info(
                f"  {i}. Fitness={ind.fitness.values[0]:.4f}, "
                f"Obstacles at: ({ind[0]:.2f}, {ind[1]:.2f}), ({ind[2]:.2f}, {ind[3]:.2f})"
            )


def main(args=None):
    rclpy.init(args=args)
    fuzzer = RVDAFFFuzzer()
    
    try:
        # Run the genetic algorithm
        hof, logbook = fuzzer.run_evolution()
        
    except KeyboardInterrupt:
        fuzzer.get_logger().info("Interrupted by user")
    finally:
        fuzzer.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
