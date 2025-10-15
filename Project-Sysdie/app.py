import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import psutil
import GPUtil
import time
import threading
from collections import deque
import numpy as np
import json
import os

class SystemMonitor:
    def __init__(self, root):
        self.root = root
        self.root.title("System Monitor Pro")
        self.root.geometry("1400x900")
        self.root.configure(bg='#2b2b2b')
        
        # Monitoring control
        self.monitoring = False
        self.update_interval = 1000  # ms
        self.max_data_points = 60
        
        # Data storage
        self.cpu_data = deque(maxlen=self.max_data_points)
        self.memory_data = deque(maxlen=self.max_data_points)
        self.disk_data = deque(maxlen=self.max_data_points)
        self.network_sent_data = deque(maxlen=self.max_data_points)
        self.network_recv_data = deque(maxlen=self.max_data_points)
        self.timestamps = deque(maxlen=self.max_data_points)
        
        # Initialize data
        self.initialize_data()
        
        # Setup GUI
        self.setup_gui()
        
        # Start monitoring
        self.start_monitoring()
    
    def initialize_data(self):
        """Initialize data with zeros"""
        for i in range(self.max_data_points):
            self.timestamps.append(i)
            self.cpu_data.append(0)
            self.memory_data.append(0)
            self.disk_data.append(0)
            self.network_sent_data.append(0)
            self.network_recv_data.append(0)
    
    def setup_gui(self):
        """Setup the GUI components"""
        # Create main frame
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Control panel
        self.setup_control_panel(main_frame)
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Setup tabs
        self.setup_dashboard_tab()
        self.setup_cpu_tab()
        self.setup_memory_tab()
        self.setup_network_tab()
        self.setup_storage_tab()
        self.setup_gpu_tab()
        self.setup_settings_tab()
    
    def setup_control_panel(self, parent):
        """Setup control panel with buttons and interval control"""
        control_frame = ttk.Frame(parent)
        control_frame.pack(fill=tk.X, pady=5)
        
        # Start/Stop buttons
        ttk.Button(control_frame, text="Start Monitoring", 
                  command=self.start_monitoring).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Stop Monitoring", 
                  command=self.stop_monitoring).pack(side=tk.LEFT, padx=5)
        
        # Interval control
        interval_frame = ttk.Frame(control_frame)
        interval_frame.pack(side=tk.RIGHT, padx=10)
        
        ttk.Label(interval_frame, text="Update Interval (ms):").pack(side=tk.LEFT)
        self.interval_var = tk.StringVar(value="1000")
        interval_spinbox = ttk.Spinbox(interval_frame, from_=500, to=10000, 
                                      increment=500, textvariable=self.interval_var,
                                      width=8, command=self.update_interval)
        interval_spinbox.pack(side=tk.LEFT, padx=5)
        
        # Export button
        ttk.Button(control_frame, text="Export Data", 
                  command=self.export_data).pack(side=tk.RIGHT, padx=5)
    
    def setup_dashboard_tab(self):
        """Setup the main dashboard tab"""
        dashboard_frame = ttk.Frame(self.notebook)
        self.notebook.add(dashboard_frame, text="Dashboard")
        
        # Real-time metrics
        self.setup_realtime_metrics(dashboard_frame)
        
        # Charts
        self.setup_dashboard_charts(dashboard_frame)
    
    def setup_realtime_metrics(self, parent):
        """Setup real-time metrics display"""
        metrics_frame = ttk.LabelFrame(parent, text="Real-time Metrics", padding=10)
        metrics_frame.pack(fill=tk.X, pady=5)
        
        # CPU
        cpu_frame = ttk.Frame(metrics_frame)
        cpu_frame.pack(fill=tk.X, pady=2)
        ttk.Label(cpu_frame, text="CPU Usage:").pack(side=tk.LEFT)
        self.cpu_label = ttk.Label(cpu_frame, text="0%", foreground="blue")
        self.cpu_label.pack(side=tk.LEFT, padx=10)
        
        # Memory
        memory_frame = ttk.Frame(metrics_frame)
        memory_frame.pack(fill=tk.X, pady=2)
        ttk.Label(memory_frame, text="Memory Usage:").pack(side=tk.LEFT)
        self.memory_label = ttk.Label(memory_frame, text="0%", foreground="green")
        self.memory_label.pack(side=tk.LEFT, padx=10)
        
        # GPU
        gpu_frame = ttk.Frame(metrics_frame)
        gpu_frame.pack(fill=tk.X, pady=2)
        ttk.Label(gpu_frame, text="GPU Usage:").pack(side=tk.LEFT)
        self.gpu_label = ttk.Label(gpu_frame, text="0%", foreground="red")
        self.gpu_label.pack(side=tk.LEFT, padx=10)
        
        # Network
        network_frame = ttk.Frame(metrics_frame)
        network_frame.pack(fill=tk.X, pady=2)
        ttk.Label(network_frame, text="Network:").pack(side=tk.LEFT)
        self.network_label = ttk.Label(network_frame, text="↑ 0 KB/s ↓ 0 KB/s")
        self.network_label.pack(side=tk.LEFT, padx=10)
    
    def setup_dashboard_charts(self, parent):
        """Setup dashboard charts"""
        chart_frame = ttk.Frame(parent)
        chart_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create figure for dashboard
        self.dashboard_fig = Figure(figsize=(12, 8), dpi=100)
        self.dashboard_fig.patch.set_facecolor('#2b2b2b')
        
        # Create subplots
        self.cpu_ax = self.dashboard_fig.add_subplot(221)
        self.memory_ax = self.dashboard_fig.add_subplot(222)
        self.network_ax = self.dashboard_fig.add_subplot(223)
        self.disk_ax = self.dashboard_fig.add_subplot(224)
        
        # Configure subplots
        self.configure_plot(self.cpu_ax, "CPU Usage (%)", "blue")
        self.configure_plot(self.memory_ax, "Memory Usage (%)", "green")
        self.configure_plot(self.network_ax, "Network Usage (KB/s)", "orange")
        self.configure_plot(self.disk_ax, "Disk Usage (%)", "red")
        
        # Create canvas
        self.dashboard_canvas = FigureCanvasTkAgg(self.dashboard_fig, chart_frame)
        self.dashboard_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def setup_cpu_tab(self):
        """Setup CPU monitoring tab"""
        cpu_frame = ttk.Frame(self.notebook)
        self.notebook.add(cpu_frame, text="CPU")
        
        # CPU details
        details_frame = ttk.LabelFrame(cpu_frame, text="CPU Details", padding=10)
        details_frame.pack(fill=tk.X, pady=5)
        
        self.cpu_details_label = ttk.Label(details_frame, text="")
        self.cpu_details_label.pack(anchor=tk.W)
        
        # CPU usage per core
        self.setup_cpu_cores_chart(cpu_frame)
    
    def setup_cpu_cores_chart(self, parent):
        """Setup CPU cores usage chart"""
        fig = Figure(figsize=(10, 6), dpi=100)
        fig.patch.set_facecolor('#2b2b2b')
        
        self.cores_ax = fig.add_subplot(111)
        self.configure_plot(self.cores_ax, "CPU Cores Usage (%)", "purple")
        
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.cpu_cores_canvas = canvas
    
    def setup_memory_tab(self):
        """Setup memory monitoring tab"""
        memory_frame = ttk.Frame(self.notebook)
        self.notebook.add(memory_frame, text="Memory")
        
        # Memory details
        details_frame = ttk.LabelFrame(memory_frame, text="Memory Details", padding=10)
        details_frame.pack(fill=tk.X, pady=5)
        
        self.memory_details_label = ttk.Label(details_frame, text="")
        self.memory_details_label.pack(anchor=tk.W)
        
        # Pie chart
        self.setup_memory_pie_chart(memory_frame)
    
    def setup_memory_pie_chart(self, parent):
        """Setup memory pie chart"""
        fig = Figure(figsize=(8, 6), dpi=100)
        fig.patch.set_facecolor('#2b2b2b')
        
        self.pie_ax = fig.add_subplot(111)
        
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.memory_pie_canvas = canvas
    
    def setup_network_tab(self):
        """Setup network monitoring tab"""
        network_frame = ttk.Frame(self.notebook)
        self.notebook.add(network_frame, text="Network")
        
        # Network details
        details_frame = ttk.LabelFrame(network_frame, text="Network Details", padding=10)
        details_frame.pack(fill=tk.X, pady=5)
        
        self.network_details_label = ttk.Label(details_frame, text="")
        self.network_details_label.pack(anchor=tk.W)
        
        # Network chart
        self.setup_network_detailed_chart(network_frame)
    
    def setup_network_detailed_chart(self, parent):
        """Setup detailed network chart"""
        fig = Figure(figsize=(10, 6), dpi=100)
        fig.patch.set_facecolor('#2b2b2b')
        
        self.network_detailed_ax = fig.add_subplot(111)
        self.configure_plot(self.network_detailed_ax, "Network Traffic (KB/s)", "orange")
        
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.network_detailed_canvas = canvas
    
    def setup_storage_tab(self):
        """Setup storage monitoring tab"""
        storage_frame = ttk.Frame(self.notebook)
        self.notebook.add(storage_frame, text="Storage")
        
        # Storage details
        details_frame = ttk.LabelFrame(storage_frame, text="Storage Details", padding=10)
        details_frame.pack(fill=tk.X, pady=5)
        
        self.storage_details_label = ttk.Label(details_frame, text="")
        self.storage_details_label.pack(anchor=tk.W)
        
        # Storage pie chart
        self.setup_storage_pie_chart(storage_frame)
    
    def setup_storage_pie_chart(self, parent):
        """Setup storage pie chart"""
        fig = Figure(figsize=(8, 6), dpi=100)
        fig.patch.set_facecolor('#2b2b2b')
        
        self.storage_pie_ax = fig.add_subplot(111)
        
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.storage_pie_canvas = canvas
    
    def setup_gpu_tab(self):
        """Setup GPU monitoring tab"""
        gpu_frame = ttk.Frame(self.notebook)
        self.notebook.add(gpu_frame, text="GPU")
        
        # GPU details
        details_frame = ttk.LabelFrame(gpu_frame, text="GPU Details", padding=10)
        details_frame.pack(fill=tk.X, pady=5)
        
        self.gpu_details_label = ttk.Label(details_frame, text="")
        self.gpu_details_label.pack(anchor=tk.W)
        
        # GPU chart
        self.setup_gpu_chart(gpu_frame)
    
    def setup_gpu_chart(self, parent):
        """Setup GPU monitoring chart"""
        fig = Figure(figsize=(10, 6), dpi=100)
        fig.patch.set_facecolor('#2b2b2b')
        
        self.gpu_ax = fig.add_subplot(111)
        self.configure_plot(self.gpu_ax, "GPU Usage (%)", "red")
        
        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.gpu_canvas = canvas
    
    def setup_settings_tab(self):
        """Setup settings tab"""
        settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(settings_frame, text="Settings")
        
        # Alert thresholds
        alert_frame = ttk.LabelFrame(settings_frame, text="Alert Thresholds", padding=10)
        alert_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(alert_frame, text="CPU Alert Threshold (%):").pack(anchor=tk.W)
        self.cpu_alert_var = tk.StringVar(value="90")
        ttk.Entry(alert_frame, textvariable=self.cpu_alert_var).pack(fill=tk.X, pady=2)
        
        ttk.Label(alert_frame, text="Memory Alert Threshold (%):").pack(anchor=tk.W)
        self.memory_alert_var = tk.StringVar(value="85")
        ttk.Entry(alert_frame, textvariable=self.memory_alert_var).pack(fill=tk.X, pady=2)
        
        # Data retention
        retention_frame = ttk.LabelFrame(settings_frame, text="Data Retention", padding=10)
        retention_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(retention_frame, text="Max Data Points:").pack(anchor=tk.W)
        self.max_points_var = tk.StringVar(value="60")
        ttk.Entry(retention_frame, textvariable=self.max_points_var).pack(fill=tk.X, pady=2)
        
        ttk.Button(settings_frame, text="Save Settings", 
                  command=self.save_settings).pack(pady=10)
    
    def configure_plot(self, ax, title, color):
        """Configure plot appearance"""
        ax.set_facecolor('#2b2b2b')
        ax.set_title(title, color='white', fontsize=12)
        ax.tick_params(colors='white')
        ax.grid(True, alpha=0.3)
        ax.set_xlim(0, self.max_data_points)
        ax.set_ylim(0, 100)
        
        # Set spine colors
        for spine in ax.spines.values():
            spine.set_color('white')
    
    def get_system_info(self):
        """Get current system information"""
        # CPU
        cpu_percent = psutil.cpu_percent(interval=0.1)
        cpu_percent_per_core = psutil.cpu_percent(percpu=True)
        
        # Memory
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_used_gb = memory.used / (1024**3)
        memory_total_gb = memory.total / (1024**3)
        
        # Disk
        disk = psutil.disk_usage('/')
        disk_percent = disk.percent
        disk_used_gb = disk.used / (1024**3)
        disk_total_gb = disk.total / (1024**3)
        
        # Network
        network = psutil.net_io_counters()
        network_sent_kb = network.bytes_sent / 1024
        network_recv_kb = network.bytes_recv / 1024
        
        # GPU
        gpu_percent = 0
        gpu_memory_percent = 0
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]
                gpu_percent = gpu.load * 100
                gpu_memory_percent = (gpu.memoryUsed / gpu.memoryTotal) * 100
        except:
            pass
        
        return {
            'cpu_percent': cpu_percent,
            'cpu_cores': cpu_percent_per_core,
            'memory_percent': memory_percent,
            'memory_used': memory_used_gb,
            'memory_total': memory_total_gb,
            'disk_percent': disk_percent,
            'disk_used': disk_used_gb,
            'disk_total': disk_total_gb,
            'network_sent': network_sent_kb,
            'network_recv': network_recv_kb,
            'gpu_percent': gpu_percent,
            'gpu_memory_percent': gpu_memory_percent
        }
    
    def update_data(self):
        """Update monitoring data"""
        if not self.monitoring:
            return
            
        system_info = self.get_system_info()
        
        # Update data queues
        self.cpu_data.append(system_info['cpu_percent'])
        self.memory_data.append(system_info['memory_percent'])
        self.disk_data.append(system_info['disk_percent'])
        
        # Calculate network speed
        if len(self.network_sent_data) > 0:
            sent_speed = system_info['network_sent'] - self.network_sent_data[-1]
            recv_speed = system_info['network_recv'] - self.network_recv_data[-1]
        else:
            sent_speed = 0
            recv_speed = 0
        
        self.network_sent_data.append(system_info['network_sent'])
        self.network_recv_data.append(system_info['network_recv'])
        
        # Update labels
        self.cpu_label.config(text=f"{system_info['cpu_percent']:.1f}%")
        self.memory_label.config(text=f"{system_info['memory_percent']:.1f}%")
        self.gpu_label.config(text=f"{system_info['gpu_percent']:.1f}%")
        self.network_label.config(text=f"↑ {sent_speed:.1f} KB/s ↓ {recv_speed:.1f} KB/s")
        
        # Update details
        self.update_detailed_info(system_info)
        
        # Update charts
        self.update_charts(system_info)
        
        # Check alerts
        self.check_alerts(system_info)
        
        # Schedule next update
        self.root.after(self.update_interval, self.update_data)
    
    def update_detailed_info(self, system_info):
        """Update detailed information labels"""
        # CPU details
        cpu_details = f"CPU: {system_info['cpu_percent']:.1f}% | "
        cpu_details += f"Cores: {len(system_info['cpu_cores'])} | "
        cpu_details += f"Frequency: {psutil.cpu_freq().current if psutil.cpu_freq() else 'N/A'} MHz"
        self.cpu_details_label.config(text=cpu_details)
        
        # Memory details
        memory_details = f"Memory: {system_info['memory_percent']:.1f}% | "
        memory_details += f"Used: {system_info['memory_used']:.1f} GB | "
        memory_details += f"Total: {system_info['memory_total']:.1f} GB"
        self.memory_details_label.config(text=memory_details)
        
        # Network details
        network_details = f"Sent: {system_info['network_sent']:.1f} KB | "
        network_details += f"Received: {system_info['network_recv']:.1f} KB"
        self.network_details_label.config(text=network_details)
        
        # Storage details
        storage_details = f"Disk Usage: {system_info['disk_percent']:.1f}% | "
        storage_details += f"Used: {system_info['disk_used']:.1f} GB | "
        storage_details += f"Total: {system_info['disk_total']:.1f} GB"
        self.storage_details_label.config(text=storage_details)
        
        # GPU details
        gpu_details = f"GPU Usage: {system_info['gpu_percent']:.1f}% | "
        gpu_details += f"GPU Memory: {system_info['gpu_memory_percent']:.1f}%"
        self.gpu_details_label.config(text=gpu_details)
    
    def update_charts(self, system_info):
        """Update all charts"""
        self.update_dashboard_charts()
        self.update_cpu_cores_chart(system_info['cpu_cores'])
        self.update_memory_pie_chart()
        self.update_network_detailed_chart()
        self.update_storage_pie_chart()
        self.update_gpu_chart(system_info['gpu_percent'])
    
    def update_dashboard_charts(self):
        """Update dashboard charts"""
        # Clear and update CPU chart
        self.cpu_ax.clear()
        self.configure_plot(self.cpu_ax, "CPU Usage (%)", "blue")
        self.cpu_ax.plot(self.timestamps, self.cpu_data, 'b-', linewidth=2)
        
        # Clear and update Memory chart
        self.memory_ax.clear()
        self.configure_plot(self.memory_ax, "Memory Usage (%)", "green")
        self.memory_ax.plot(self.timestamps, self.memory_data, 'g-', linewidth=2)
        
        # Clear and update Network chart
        self.network_ax.clear()
        self.configure_plot(self.network_ax, "Network Usage (KB/s)", "orange")
        
        # Calculate network speeds
        if len(self.network_sent_data) > 1:
            sent_speeds = [self.network_sent_data[i] - self.network_sent_data[i-1] 
                          for i in range(1, len(self.network_sent_data))]
            recv_speeds = [self.network_recv_data[i] - self.network_recv_data[i-1] 
                          for i in range(1, len(self.network_recv_data))]
            
            self.network_ax.plot(range(1, len(sent_speeds) + 1), sent_speeds, 'r-', 
                               linewidth=2, label='Upload')
            self.network_ax.plot(range(1, len(recv_speeds) + 1), recv_speeds, 'b-', 
                               linewidth=2, label='Download')
            self.network_ax.legend()
        
        # Clear and update Disk chart
        self.disk_ax.clear()
        self.configure_plot(self.disk_ax, "Disk Usage (%)", "red")
        self.disk_ax.plot(self.timestamps, self.disk_data, 'r-', linewidth=2)
        
        self.dashboard_canvas.draw()
    
    def update_cpu_cores_chart(self, cpu_cores):
        """Update CPU cores usage chart"""
        self.cores_ax.clear()
        self.configure_plot(self.cores_ax, "CPU Cores Usage (%)", "purple")
        
        cores = list(range(1, len(cpu_cores) + 1))
        self.cores_ax.bar(cores, cpu_cores, color='purple', alpha=0.7)
        self.cores_ax.set_xlabel('Core Number', color='white')
        self.cores_ax.set_xticks(cores)
        
        self.cpu_cores_canvas.draw()
    
    def update_memory_pie_chart(self):
        """Update memory pie chart"""
        memory = psutil.virtual_memory()
        used = memory.used / (1024**3)
        available = memory.available / (1024**3)
        
        self.pie_ax.clear()
        self.pie_ax.pie([used, available], 
                       labels=['Used', 'Available'], 
                       autopct='%1.1f%%',
                       colors=['#ff6b6b', '#51cf66'])
        self.pie_ax.set_title('Memory Distribution', color='white')
        
        self.memory_pie_canvas.draw()
    
    def update_network_detailed_chart(self):
        """Update detailed network chart"""
        self.network_detailed_ax.clear()
        self.configure_plot(self.network_detailed_ax, "Network Traffic (KB/s)", "orange")
        
        if len(self.network_sent_data) > 1:
            sent_speeds = [self.network_sent_data[i] - self.network_sent_data[i-1] 
                          for i in range(1, len(self.network_sent_data))]
            recv_speeds = [self.network_recv_data[i] - self.network_recv_data[i-1] 
                          for i in range(1, len(self.network_recv_data))]
            
            self.network_detailed_ax.plot(range(len(sent_speeds)), sent_speeds, 
                                        'r-', linewidth=2, label='Upload')
            self.network_detailed_ax.plot(range(len(recv_speeds)), recv_speeds, 
                                        'b-', linewidth=2, label='Download')
            self.network_detailed_ax.legend()
        
        self.network_detailed_canvas.draw()
    
    def update_storage_pie_chart(self):
        """Update storage pie chart"""
        disk = psutil.disk_usage('/')
        used = disk.used / (1024**3)
        free = disk.free / (1024**3)
        
        self.storage_pie_ax.clear()
        self.storage_pie_ax.pie([used, free], 
                               labels=['Used', 'Free'], 
                               autopct='%1.1f%%',
                               colors=['#ffa94d', '#4dabf7'])
        self.storage_pie_ax.set_title('Storage Distribution', color='white')
        
        self.storage_pie_canvas.draw()
    
    def update_gpu_chart(self, gpu_percent):
        """Update GPU chart"""
        # For simplicity, we'll just show current GPU usage
        # In a real implementation, you'd want to track GPU usage over time
        self.gpu_ax.clear()
        self.configure_plot(self.gpu_ax, "GPU Usage (%)", "red")
        self.gpu_ax.bar([1], [gpu_percent], color='red', alpha=0.7)
        self.gpu_ax.set_xticks([])
        
        self.gpu_canvas.draw()
    
    def check_alerts(self, system_info):
        """Check for threshold alerts"""
        try:
            cpu_threshold = float(self.cpu_alert_var.get())
            memory_threshold = float(self.memory_alert_var.get())
            
            if system_info['cpu_percent'] > cpu_threshold:
                self.show_alert(f"High CPU usage: {system_info['cpu_percent']:.1f}%")
            
            if system_info['memory_percent'] > memory_threshold:
                self.show_alert(f"High Memory usage: {system_info['memory_percent']:.1f}%")
                
        except ValueError:
            pass
    
    def show_alert(self, message):
        """Show alert message"""
        messagebox.showwarning("System Alert", message)
    
    def start_monitoring(self):
        """Start system monitoring"""
        self.monitoring = True
        self.update_data()
    
    def stop_monitoring(self):
        """Stop system monitoring"""
        self.monitoring = False
    
    def update_interval(self):
        """Update monitoring interval"""
        try:
            self.update_interval = int(self.interval_var.get())
        except ValueError:
            self.update_interval = 1000
    
    def save_settings(self):
        """Save application settings"""
        try:
            settings = {
                'update_interval': self.update_interval,
                'max_data_points': int(self.max_points_var.get()),
                'cpu_alert_threshold': float(self.cpu_alert_var.get()),
                'memory_alert_threshold': float(self.memory_alert_var.get())
            }
            
            with open('monitor_settings.json', 'w') as f:
                json.dump(settings, f)
            
            messagebox.showinfo("Settings", "Settings saved successfully!")
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid setting value: {e}")
    
    def export_data(self):
        """Export monitoring data to file"""
        try:
            data = {
                'timestamps': list(self.timestamps),
                'cpu_usage': list(self.cpu_data),
                'memory_usage': list(self.memory_data),
                'disk_usage': list(self.disk_data),
                'network_sent': list(self.network_sent_data),
                'network_recv': list(self.network_recv_data)
            }
            
            with open('system_monitor_export.json', 'w') as f:
                json.dump(data, f, indent=2)
            
            messagebox.showinfo("Export", "Data exported successfully to system_monitor_export.json")
            
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export data: {e}")

def main():
    """Main function to run the application"""
    try:
        root = tk.Tk()
        app = SystemMonitor(root)
        root.mainloop()
    except Exception as e:
        print(f"Error starting application: {e}")
        messagebox.showerror("Error", f"Failed to start application: {e}")

if __name__ == "__main__":
    main()
