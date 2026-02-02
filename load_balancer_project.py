import streamlit as st
import random
import time
from typing import List, Dict, Any

# --- 1. System Component Classes ---

class Server:
    """Represents a single backend server with processing capability."""
    def __init__(self, server_id: int, max_capacity: int = 5):
        self.server_id = server_id
        self.max_capacity = max_capacity
        self.active_requests: List[Dict[str, Any]] = []
        self.total_processed = 0

    def add_request(self, request_id: int, processing_time: int, arrival_time: float) -> bool:
        """Attempts to add a request. Returns True on success, False if server is full."""
        if len(self.active_requests) < self.max_capacity:
            self.active_requests.append({
                'id': request_id,
                'time_needed': processing_time,
                'arrival_time': arrival_time,
                'server_id': self.server_id,        # ✅ store server id
                'original_time': processing_time    # ✅ store original processing time
            })
            return True
        return False

    def tick(self, time_slice: float = 0.5) -> List[Dict[str, Any]]:
        """Simulates processing of active requests over a time slice.
        Returns a list of completed requests."""
        completed_requests = []
        new_active_requests = []
        
        current_time = time.time()
        
        for req in self.active_requests:
            req['time_needed'] -= time_slice
            
            if req['time_needed'] <= 0:
                req['completion_time'] = current_time
                completed_requests.append(req)
                self.total_processed += 1
            else:
                new_active_requests.append(req)

        self.active_requests = new_active_requests
        return completed_requests

    @property
    def current_load(self) -> int:
        """Returns the number of active requests currently being processed."""
        return len(self.active_requests)


class LoadBalancer:
    """Manages a pool of servers and distributes incoming requests."""
    def __init__(self, num_servers: int, server_capacity: int):
        self.servers: List[Server] = [Server(i + 1, server_capacity) for i in range(num_servers)]
        self.rr_counter = 0
        self.request_queue: List[Dict[str, Any]] = []  # FIFO queue

    def _get_server_by_rr(self) -> Server:
        """Implements the Round Robin algorithm."""
        server = self.servers[self.rr_counter % len(self.servers)]
        self.rr_counter = (self.rr_counter + 1) % len(self.servers)
        return server

    def _get_server_by_least_connections(self) -> Server:
        """Implements the Least Connections algorithm."""
        return min(self.servers, key=lambda s: s.current_load)

    def distribute_request(self, request_id: int, processing_time: int, algorithm: str) -> bool:
        """Routes a new request based on the specified algorithm."""
        if algorithm == 'rr':
            target_server = self._get_server_by_rr()
        elif algorithm == 'lc':
            target_server = self._get_server_by_least_connections()
        else:
            return False

        arrival_time = time.time()
        
        if target_server.add_request(request_id, processing_time, arrival_time):
            return True
        else:
            # Server is full → queue it
            self.request_queue.append({
                'id': request_id, 
                'processing_time': processing_time, 
                'arrival_time': arrival_time,
                'algorithm': algorithm
            })
            return False

    def process_all_servers(self, time_slice: float = 0.5) -> List[Dict[str, Any]]:
        """Process requests on all servers and return completed ones."""
        all_completed = []
        for server in self.servers:
            all_completed.extend(server.tick(time_slice))
        return all_completed
    
    def attempt_queue_dispatch(self):
        """Move queued requests to available servers (FIFO)."""
        if not self.request_queue:
            return 
        
        available_servers = [s for s in self.servers if s.current_load < s.max_capacity]
        available_servers.sort(key=lambda s: s.current_load)
        
        for server in available_servers:
            if not self.request_queue:
                break
            queued_req = self.request_queue.pop(0)
            server.add_request(
                queued_req['id'], 
                queued_req['processing_time'], 
                queued_req['arrival_time']
            )


# --- 2. Simulation Setup and Execution ---

def run_simulation(algorithm: str, num_servers: int, total_requests: int, server_capacity: int, request_stream: List) -> Dict[str, Any]:
    """Runs the simulation for a given algorithm."""
    lb = LoadBalancer(num_servers=num_servers, server_capacity=server_capacity)
    request_queue = list(request_stream)
    completed_requests: List[Dict[str, Any]] = []
    
    time_slice = 0.5 
    max_sim_ticks = total_requests * 10 
    tick_count = 0
    
    start_time = time.time()
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    while (request_queue or lb.request_queue or any(s.current_load > 0 for s in lb.servers)) and tick_count < max_sim_ticks:
        
        # 1. Distribute new requests
        for _ in range(random.randint(1, 3)):
            if request_queue:
                req = request_queue.pop(0)
                lb.distribute_request(req['id'], req['processing_time'], algorithm)
        
        # 2. Process requests
        finished_in_tick = lb.process_all_servers(time_slice)
        
        # 3. Try dispatching queued requests
        lb.attempt_queue_dispatch()
        
        # 4. Collect completed requests
        for completed_req in finished_in_tick:
            latency = completed_req['completion_time'] - completed_req['arrival_time']
            completed_requests.append({
                'id': completed_req['id'],
                'server_id': completed_req['server_id'],     # ✅ fixed
                'latency': latency,
                'processing_time': completed_req['original_time']  # ✅ use original time
            })
            
        tick_count += 1
        
        # Update progress bar
        progress_val = len(completed_requests) / total_requests
        if progress_val > 1.0: progress_val = 1.0
        progress_bar.progress(progress_val)
        status_text.text(f"{algorithm.upper()} - Queue Size: {len(lb.request_queue)}")
        
    progress_bar.progress(1.0)
    status_text.text(f"{algorithm.upper()} Simulation Complete. Total Ticks: {tick_count}")
    end_time = time.time()
    
    if not completed_requests:
        return {'error': 'No requests completed.'}
        
    total_latency = sum(r['latency'] for r in completed_requests)
    avg_latency = total_latency / len(completed_requests)
    total_processing_work = sum(r['processing_time'] for r in completed_requests)
    
    return {
        'algorithm': algorithm,
        'requests_processed': len(completed_requests),
        'avg_latency': avg_latency,
        'total_work_done': total_processing_work,
        'requests_per_server': [s.total_processed for s in lb.servers],
        'sim_duration': end_time - start_time,
        'final_queue_size': len(lb.request_queue)
    }


# --- 3. Streamlit UI ---

def main():
    st.set_page_config(layout="wide", page_title="Load Balancer Simulator")

    st.markdown("""
        <style>
            .stApp { background-color: #1f2937; color: white; font-family: 'Inter', sans-serif; }
            h1 { color: #38bdf8; text-align: center; font-size: 3rem; font-weight: 800; }
            .stSlider > div > div:first-child { color: #9ca3af; }
            .stProgress > div > div > div { background-color: #3b82f6; }
        </style>
    """, unsafe_allow_html=True)
        
    st.markdown("<h1>Load Balancer Simulator (with Queue)</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #9ca3af; font-size: 1.25rem;'>Simulating Request Scheduling across Distributed Systems</p>", unsafe_allow_html=True)
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    with col1:
        num_servers = st.slider("Number of Servers", 1, 10, 3, 1)
    with col2:
        total_requests = st.slider("Total Requests", 10, 100, 30, 5)
        
    server_capacity = 5
    st.info(f"Server Capacity: **{server_capacity}** concurrent requests each. Requests that exceed capacity now wait in a **FIFO Queue**.")
    
    @st.cache_data
    def generate_request_stream(count):
        random.seed(12345) 
        return [{'id': i + 1, 'processing_time': random.randint(2, 8)} for 
        i in range(count)]
        
    request_stream = generate_request_stream(total_requests)

    if st.button("Start Simulation", type="primary", use_container_width=True):
        st.subheader("Simulation Running...")
        
        rr_placeholder = st.empty()
        rr_placeholder.markdown("### 🔵 Round Robin (RR) Results")
        rr_results = run_simulation('rr', num_servers, total_requests, server_capacity, request_stream)
        
        lc_placeholder = st.empty()
        lc_placeholder.markdown("### 🟢 Least Connections (LC) Results")
        random.seed(12345) 
        lc_results = run_simulation('lc', num_servers, total_requests, server_capacity, request_stream)
        
        st.success("All Simulations Complete!")
        
        if 'avg_latency' in rr_results and 'avg_latency' in lc_results:
            st.markdown("---")
            st.markdown("## 🥇 Comparative Analysis", unsafe_allow_html=True)

            rr_latency = float(f"{rr_results['avg_latency']:.4f}")
            lc_latency = float(f"{lc_results['avg_latency']:.4f}")
            winner = 'Round Robin' if rr_latency < lc_latency else 'Least Connections'
            
            st.markdown(f"""
                <div style='background-color: #064e3b; padding: 15px; border-radius: 10px; text-align: center; margin-bottom: 20px;'>
                    <span style='font-size: 1.5rem; font-weight: bold; color: #a7f3d0;'>Winner: {winner}</span>
                </div>
            """, unsafe_allow_html=True)

            import pandas as pd
            data = {
                'Metric': ['Requests Processed', 'Avg Latency (s)', 'Total Work Done (Sim Units)', 'Final Queue Size'],
                'Round Robin': [
                    rr_results['requests_processed'],
                    rr_latency,
                    int(rr_results['total_work_done']),
                    rr_results['final_queue_size']
                ],
                'Least Connections': [
                    lc_results['requests_processed'],
                    lc_latency,
                    int(lc_results['total_work_done']),
                    lc_results['final_queue_size']
                ]
            }
            df = pd.DataFrame(data).set_index('Metric')
            
            def highlight_min_latency(row):
                if row.name == 'Avg Latency (s)':
                    is_min = row == row.min()
                    return ['background-color: #10b981; color: black;' if v else '' for v in is_min]
                return [''] * len(row)

            st.dataframe(df.style.apply(highlight_min_latency, axis=1), use_container_width=True)
            
            st.subheader("Server Workload Distribution")
            workload_df = pd.DataFrame({
                'Server': [f'Server {i+1}' for i in range(num_servers)],
                'Round Robin': rr_results['requests_per_server'],
                'Least Connections': lc_results['requests_per_server']
            }).set_index('Server')
            
            st.dataframe(workload_df, use_container_width=True)

if __name__ == "__main__":
    main()
