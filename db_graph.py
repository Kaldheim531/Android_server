import matplotlib.pyplot as plt
import psycopg2
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
import matplotlib.patches as mpatches
from datetime import datetime
import warnings
warnings.filterwarnings("ignore")
from matplotlib.animation import FuncAnimation

class RealTimeRSRPMonitor:
    def __init__(self, update_interval=10):
        self.update_interval = update_interval
        self.connection_params = {
            "dbname": "location_tracking_db",
            "host": "localhost",
            "user": "postgres",
            "password": "123456",
            "port": "5432"
        }
        
        self.fig, self.ax = plt.subplots(figsize=(14, 8))
        self.setup_plot()
        self.update_data()
        
    def setup_plot(self):
        self.ax.set_xlabel('Долгота', fontsize=12, fontweight='bold')
        self.ax.set_ylabel('Широта', fontsize=12, fontweight='bold')
        self.ax.set_title('Карта покрытия сети по метрике RSRP', 
                         fontsize=14, fontweight='bold', pad=20)
        self.ax.grid(True, alpha=0.3, linestyle='--')
        self.ax.ticklabel_format(style='plain', axis='both')
        
        self.scatter = self.ax.scatter([], [], c=[], cmap='RdYlGn', 
                                       vmin=-140, vmax=-70, 
                                       s=60, alpha=0.9, edgecolors='black', linewidth=0.5)
        self.line, = self.ax.plot([], [], 'k-', alpha=0.2, linewidth=0.5)
        
        self.cbar = self.fig.colorbar(self.scatter, ax=self.ax, orientation='vertical', pad=0.02, aspect=25)
        self.cbar.set_label('RSRP (дБм)', fontsize=12, fontweight='bold')
        self.setup_colorbar()
        
        self.update_time_text = self.ax.text(1.02, 0.02, '', transform=self.ax.transAxes,
                                           verticalalignment='bottom', fontsize=10,
                                           bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.7))
        
        
        self.fig.tight_layout(rect=[0, 0, 0.82, 1])
        
    def setup_colorbar(self):
        self.cbar.set_ticks([-140, -125, -110, -95, -80, -70])
        self.cbar.set_ticklabels([
            '-140 (очень плохо)', 
            '-125 (плохо)', 
            '-110 (удовл.)', 
            '-95 (хорошо)', 
            '-80 (отлично)', 
            '-70 (отлично)'
        ])
        self.cbar.ax.tick_params(labelsize=9)
    
  
    
    def fetch_data_from_db(self):
        
            conn = psycopg2.connect(**self.connection_params)
            cursor = conn.cursor()
            
            query = """
            SELECT lat, long, rsrp
            FROM location_data
            WHERE rsrp IS NOT NULL 
            ORDER BY timestamp
            """
            
            cursor.execute(query)
            data = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            if data:
                lats = np.array([row[0] for row in data])
                longs = np.array([row[1] for row in data])
                rsrp_values = np.array([row[2] for row in data])
                
                return lats, longs, rsrp_values
            else:
                return np.array([]), np.array([]), np.array([])
                
       
    
    def update_data(self, frame=0):
        lats, longs, rsrp_values = self.fetch_data_from_db()
        
        
        
        self.scatter.remove()
        
        self.scatter = self.ax.scatter(longs, lats, c=rsrp_values, cmap='RdYlGn',
                                      vmin=-140, vmax=-70, 
                                      s=60, alpha=0.9, edgecolors='black', linewidth=0.5)
        
        self.line.set_data(longs, lats)
        self.cbar.update_normal(self.scatter)
        
       
        
        if len(longs) > 0 and len(lats) > 0:
            x_padding = (longs.max() - longs.min()) * 0.05
            y_padding = (lats.max() - lats.min()) * 0.05
            
            self.ax.set_xlim(longs.min() - x_padding, longs.max() + x_padding)
            self.ax.set_ylim(lats.min() - y_padding, lats.max() + y_padding)
            
            self.ax.yaxis.set_major_formatter(plt.FormatStrFormatter('%.6f'))
            self.ax.xaxis.set_major_formatter(plt.FormatStrFormatter('%.6f'))
        
       
    
    def run(self):
        ani = FuncAnimation(self.fig, self.update_data, 
                          interval=self.update_interval * 1000,
                          cache_frame_data=False)
        plt.show()

if __name__ == "__main__":
    monitor = RealTimeRSRPMonitor(update_interval=10)
    monitor.run()