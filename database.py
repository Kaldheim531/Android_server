import zmq
import json
import datetime
import psycopg2
	
class ZMQServer:
    def __init__(self, port=8888):
        self.port = port
        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.REP)
        self.packet_count = 0
        self.log_file = "location_data.json"
        
       
        self.conn = psycopg2.connect(
            dbname="postgres",  
            host="localhost", 
            user="postgres", 
            password="123456", 
            port="5432"
        )
        self.conn.autocommit = True 
        self.cursor = self.conn.cursor()
        
        self.conn.close()
        self.conn = psycopg2.connect(
            dbname="location_tracking_db", 
            host="localhost", 
            user="postgres", 
            password="123456",
            port="5432"
        )
        self.cursor = self.conn.cursor()
        
       
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS location_data (
                id SERIAL PRIMARY KEY,
                lat REAL NOT NULL,
                long REAL NOT NULL,
                altitude REAL,
                rsrp REAL,
                rsrq REAL,
                rssi REAL,
                timestamp BIGINT,
                server_timestamp TIMESTAMP,
                packet_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()
        
       
        
    def start(self):
        self.socket.bind(f"tcp://*:{self.port}")
        
        while True:
            try:
                message = self.socket.recv_string(zmq.NOBLOCK)
                self.packet_count += 1
                server_time = datetime.datetime.now()
                
                try:
                    location_data = json.loads(message)
                    
                    location_data['server_timestamp'] = server_time.strftime("%Y-%m-%d %H:%M:%S")
                    location_data['packet_id'] = self.packet_count
                    
                   
                    self.cursor.execute("""
                        INSERT INTO location_data 
                        (lat, long, altitude, rsrp, rsrq, rssi, timestamp, server_timestamp, packet_id) 
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        location_data.get('lat'),
                        location_data.get('long'), 
                        location_data.get('altitude'),
                        location_data.get('rsrp'),     
                        location_data.get('rsrq'),      
                        location_data.get('rssi'),      
                        location_data.get('timestamp'),
                        server_time,
                        self.packet_count
                    ))
                    
                    self.conn.commit()
                    

                    print(f"[{server_time}] Packet #{self.packet_count}")
                    print(f"   Coordinates: {location_data.get('lat')}, {location_data.get('long')}")
                    print(f"   Altitude: {location_data.get('altitude', 'N/A')}")
                    if location_data.get('rsrp'):
                        print(f"   RSRP: {location_data.get('rsrp')} dBm")
                    if location_data.get('rsrq'):
                        print(f"   RSRQ: {location_data.get('rsrq')} dB")
                    if location_data.get('rssi'):
                        print(f"   RSSI: {location_data.get('rssi')} dBm")
                    print("    Saved to database")
                    
                    self._save_to_file(location_data)
                    
                except json.JSONDecodeError as e:
                    print(f"JSON decode error: {e}")
                
                response = json.dumps({
                    "status": "success", 
                    "received_packet": self.packet_count,
                    "server_time": server_time.strftime("%Y-%m-%d %H:%M:%S")
                })
                self.socket.send_string(response)
                
            except zmq.Again:
                continue
            except KeyboardInterrupt:
                print("\n Сервер остановлен")
                break
                    
    def _save_to_file(self, data):
        try:
            try:
                with open(self.log_file, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                existing_data = []
            
            if isinstance(existing_data, list):
                existing_data.append(data)
            else:
                existing_data = [existing_data, data]
            
            with open(self.log_file, 'w', encoding='utf-8') as f:
                json.dump(existing_data, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            print(f"File save error: {e}")
    
   

if __name__ == "__main__":
    server = ZMQServer(8888)
    server.start()