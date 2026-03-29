"""
RV-DAFF Integration Orchestrator
================================
Master controller that coordinates all three modules for end-to-end testing.

This script manages:
1. Launching Gazebo simulation
2. Starting Bridge, Monitor, and Fuzzer nodes
3. Coordinating the evaluation loop
4. Collecting results
"""

import subprocess
import time
import signal
import sys
import os
from datetime import datetime


class RVDAFFOrchestrator:
    """Master controller for RV-DAFF system integration."""
    
    def __init__(self):
        self.processes = []
        self.results_dir = "/home/pes2ug23cs442/rv-daff-nshell/results"
        os.makedirs(self.results_dir, exist_ok=True)
        
        # Setup signal handler for clean shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        
    def signal_handler(self, sig, frame):
        """Handle Ctrl+C gracefully."""
        print("\n\n🛑 Shutting down RV-DAFF system...")
        self.cleanup()
        sys.exit(0)
    
    def cleanup(self):
        """Terminate all spawned processes."""
        print("Cleaning up processes...")
        for proc in self.processes:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        print("✅ All processes terminated")
    
    def run_command(self, command, description, background=True, shell=True):
        """Run a command and optionally keep it in background."""
        print(f"▶️  {description}...")
        
        if background:
            proc = subprocess.Popen(
                command,
                shell=shell,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=os.setsid if not shell else None
            )
            self.processes.append(proc)
            print(f"   PID: {proc.pid}")
            return proc
        else:
            result = subprocess.run(command, shell=shell, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"   ⚠️  Error: {result.stderr}")
            return result
    
    def check_ros2_environment(self):
        """Verify ROS 2 environment is properly sourced."""
        print("\n🔍 Checking ROS 2 environment...")
        result = subprocess.run(
            "ros2 topic list",
            shell=True,
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print("✅ ROS 2 environment ready")
            return True
        else:
            print("❌ ROS 2 environment not sourced!")
            print("   Run: source /opt/ros/jazzy/setup.bash")
            return False
    
    def launch_gazebo(self, headless=True):
        """Launch Gazebo simulation."""
        print("\n🌍 Launching Gazebo...")
        
        if headless:
            cmd = "gzserver --verbose"  # Headless mode
            desc = "Starting Gazebo server (headless)"
        else:
            cmd = "gazebo --verbose"  # GUI mode
            desc = "Starting Gazebo with GUI"
        
        # Note: This assumes Gazebo is installed
        # For now, we'll skip actual Gazebo launch in MVP testing
        print("   ℹ️  Gazebo launch skipped (install pending)")
        print("   TODO: Install Gazebo Classic 11")
        return None
    
    def launch_bridge(self):
        """Launch the Bridge node."""
        print("\n🌉 Launching Bridge node...")
        cmd = "ros2 run rv_daff_bridge bridge_node"
        return self.run_command(cmd, "Bridge node", background=True)
    
    def launch_monitor(self):
        """Launch the Monitor node."""
        print("\n👁️  Launching Monitor node...")
        cmd = "ros2 run rv_daff_monitor monitor_node"
        return self.run_command(cmd, "Monitor node", background=True)
    
    def launch_fuzzer(self, enhanced=True):
        """Launch the Fuzzer node."""
        print("\n🧬 Launching Fuzzer node...")
        node_name = "fuzzer_enhanced" if enhanced else "fuzzer_node"
        cmd = f"ros2 run rv_daff_fuzzer {node_name}"
        return self.run_command(cmd, "Fuzzer node (with dashboard)", background=True)
    
    def run_standalone_fuzzer_test(self):
        """Run fuzzer in standalone test mode (no Gazebo needed)."""
        print("\n" + "="*80)
        print("🧪 RV-DAFF STANDALONE TEST MODE")
        print("="*80)
        print("\nThis mode tests the fuzzer with simulated evaluations.")
        print("For full integration, Gazebo and TurtleBot3 are required.\n")
        
        # Check environment
        if not self.check_ros2_environment():
            return False
        
        print("\n▶️  Running Enhanced Fuzzer with Live Dashboard...")
        print("   (This will take ~1-2 minutes)\n")
        
        time.sleep(1)
        
        # Run fuzzer (foreground for this test)
        cmd = "ros2 run rv_daff_fuzzer fuzzer_enhanced"
        result = self.run_command(cmd, "Fuzzer execution", background=False)
        
        print("\n✅ Standalone test complete!")
        print(f"📊 Results saved in: {self.results_dir}")
        
        return True
    
    def run_full_integration(self):
        """Run full integrated system (requires all components)."""
        print("\n" + "="*80)
        print("🚀 RV-DAFF FULL INTEGRATION MODE")
        print("="*80)
        
        # Check environment
        if not self.check_ros2_environment():
            return False
        
        try:
            # Launch components in order
            gazebo_proc = self.launch_gazebo(headless=True)
            time.sleep(3)  # Wait for Gazebo to initialize
            
            bridge_proc = self.launch_bridge()
            time.sleep(2)
            
            monitor_proc = self.launch_monitor()
            time.sleep(2)
            
            fuzzer_proc = self.launch_fuzzer(enhanced=True)
            
            print("\n" + "="*80)
            print("✅ All components launched!")
            print("="*80)
            print("\nMonitoring execution...")
            print("Press Ctrl+C to stop\n")
            
            # Wait for fuzzer to complete or user interrupt
            if fuzzer_proc:
                fuzzer_proc.wait()
            
            print("\n✅ Execution complete!")
            
        except Exception as e:
            print(f"\n❌ Error during execution: {e}")
        finally:
            self.cleanup()
    
    def print_menu(self):
        """Display menu options."""
        print("\n" + "="*80)
        print("🎯 RV-DAFF INTEGRATION ORCHESTRATOR")
        print("="*80)
        print("\nAvailable Modes:")
        print("  1. Standalone Fuzzer Test (No Gazebo - Quick Test)")
        print("  2. Full Integration Mode (Requires Gazebo + TurtleBot3)")
        print("  3. Launch Components Individually")
        print("  4. Exit")
        print("\n" + "-"*80)
    
    def run_interactive(self):
        """Run in interactive mode."""
        while True:
            self.print_menu()
            choice = input("Select mode [1-4]: ").strip()
            
            if choice == "1":
                self.run_standalone_fuzzer_test()
                input("\nPress Enter to continue...")
            elif choice == "2":
                print("\n⚠️  Full integration requires:")
                print("   - Gazebo Classic 11")
                print("   - TurtleBot3 packages")
                print("   - Trained TD3 agent")
                confirm = input("\nProceed? [y/N]: ").strip().lower()
                if confirm == 'y':
                    self.run_full_integration()
                input("\nPress Enter to continue...")
            elif choice == "3":
                self.launch_components_menu()
            elif choice == "4":
                print("\n👋 Goodbye!")
                break
            else:
                print("❌ Invalid choice. Try again.")
    
    def launch_components_menu(self):
        """Menu for launching individual components."""
        print("\n📦 Launch Individual Components:")
        print("  1. Bridge Node")
        print("  2. Monitor Node")
        print("  3. Fuzzer Node (Enhanced)")
        print("  4. Back")
        
        choice = input("\nSelect component [1-4]: ").strip()
        
        if choice == "1":
            self.launch_bridge()
        elif choice == "2":
            self.launch_monitor()
        elif choice == "3":
            self.launch_fuzzer()
        elif choice == "4":
            return
        
        if choice in ["1", "2", "3"]:
            print("\n✅ Component launched in background")
            print("   Use 'ros2 node list' to verify")
            input("\nPress Enter to continue...")


def main():
    """Main entry point."""
    orchestrator = RVDAFFOrchestrator()
    
    # Check if running with command line arguments
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        if mode == "standalone":
            orchestrator.run_standalone_fuzzer_test()
        elif mode == "full":
            orchestrator.run_full_integration()
        else:
            print(f"Unknown mode: {mode}")
            print("Usage: python orchestrator.py [standalone|full]")
    else:
        # Interactive mode
        orchestrator.run_interactive()


if __name__ == "__main__":
    main()
