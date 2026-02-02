import streamlit as st
import random
import time
from typing import List, Dict, Any
import pandas as pd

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
                'arrival_time': arrival_time
            })
            return True
        return False

    def tick(self, time_slice: float = 0.5) -> List[Dict[str, Any]]:
        """Simulates processing of active requests over a time slice.
        Returns a list of completed requests."""
        completed_requests = []
        new_active_requests = []
        
        # Simulate time passing, reducing remaining processing time
        for req in self.active_requests:
            req['time_needed'] -= time_slice
            
            if req['time_needed'] <= 0:
                req['completion_time'] = time.time()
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
    """Manages a pool of servers and distributes incoming requests using only Round Robin."""
    def __init__(self, num_servers: int, server_capacity: int):
        self.servers: List[Server] = [Server(i + 1, server_capacity) for i in range(num_servers)]
        self.rr_counter = 0
        self.request_queue: List[Dict[str, Any]] = []

    def _get_server_by_rr(self) -> Server:
        """Implements the Round Robin algorithm."""
        server = self.servers[self.rr_counter % len(self.servers)]
        self.rr_counter = (self.rr_counter + 1) % len(self.servers)
        return server

    # Removed: _get_server_by_least_connections()

    def distribute_request(self, request_id: int, processing_time: int) -> tuple[bool, str, int]:
        """
        Routes a new request using only Round Robin.
        Returns (success, log_message, target_server_id)
        """
        target_server = self._get_server_by_rr()
        log_msg = "Route: Round Robin"
        arrival_time = time.time()
        target_id = target_server.server_id
        
        # Attempt to add request to the server
        if target_server.add_request(request_id, processing_time, arrival_time):
            log_msg += f" -> Accepted by Server {target_id}. Load: {target_server.current_load}"
            return True, log_msg, target_id
        else:
            # Server is full: add to the queue (FIFO)
            self.request_queue.append({
                'id': request_id, 
                'processing_time': processing_time, 
                'arrival_time': arrival_time,
            })
            log_msg = f"Queue: Server {target_id} full ({target_server.max_capacity}). Request {request_id} sent to FIFO Queue. Current Queue Size: {len(self.request_queue)}"
            return False, log_msg, 0

    def process_all_servers(self, time_slice: float = 0.5) -> List[Dict[str, Any]]:
        """Invokes the 'tick' method on all servers and collects completed requests."""
        all_completed = []
        for server in self.servers:
            all_completed.extend(server.tick(time_slice))
        return all_completed
    
    def attempt_queue_dispatch(self, status_log):
        """
        Checks for available server capacity and dispatches requests from the queue (FIFO).
        """
        if not self.request_queue:
            return 
        
        available_servers = [s for s in self.servers if s.current_load < s.max_capacity]
        available_servers.sort(key=lambda s: s.current_load)
        
        dispatched_count = 0
        
        for server in available_servers:
            if not self.request_queue:
                break
                
            # Pull the oldest request (FIFO)
            queued_req = self.request_queue.pop(0)
            
            # Dispatch the request to the available server
            server.add_request(
                queued_req['id'], 
                queued_req['processing_time'], 
                queued_req['arrival_time']
            )
            dispatched_count += 1
            status_log.write(f"  [QUEUE DISPATCH] -> Request {queued_req['id']} pulled by Server {server.server_id}. Queue remaining: {len(self.request_queue)}")
            
        if dispatched_count > 0:
            status_log.write(f"  [QUEUE DISPATCH] Completed {dispatched_count} dispatches this tick.")


# --- 2. Simulation Setup and Execution ---

def run_simulation(num_servers: int, total_requests: int, server_capacity: int, request_stream: List, status_log) -> Dict[str, Any]:
    """Runs the simulation for Round Robin only."""
    lb = LoadBalancer(num_servers=num_servers, server_capacity=server_capacity)
    request_queue = list(request_stream)
    completed_requests: List[Dict[str, Any]] = []
    
    time_slice = 0.5 
    max_sim_ticks = total_requests * 10 
    tick_count = 0
    
    start_time = time.time()
    
    
    while (request_queue or lb.request_queue or any(s.current_load > 0 for s in lb.servers)) and tick_count < max_sim_ticks:
        
        status_log.write(f"**--- TICK {tick_count + 1} (ROUND ROBIN) ---**")
        
        # 1. Distribute new requests (random batch size)
        new_arrival_count = random.randint(1, 3)
        
        for _ in range(new_arrival_count):
            if request_queue:
                req = request_queue.pop(0)
                # Note: No 'algorithm' parameter needed now
                success, log_msg, target_id = lb.distribute_request(req['id'], req['processing_time'])
                status_log.write(f"  [ARRIVAL R{req['id']}] {log_msg}")

        # 2. Process requests on all servers
        finished_in_tick = lb.process_all_servers(time_slice)
        
        for completed_req in finished_in_tick:
            latency = completed_req['completion_time'] - completed_req['arrival_time']
            
            completed_requests.append({
                'id': completed_req['id'],
                'server_id': completed_req['arrival_time'], 
                'latency': latency,
                'processing_time': completed_req['time_needed'] + time_slice
            })
            status_log.write(f"  [COMPLETED] -> Request {completed_req['id']} finished. Latency: {latency:.4f}s")
            
        # 3. Attempt to dispatch requests from the queue to newly freed servers
        lb.attempt_queue_dispatch(status_log)
            
        tick_count += 1
        
        time.sleep(0.01) # Small pause for log visibility

    # Final log messages
    if tick_count >= max_sim_ticks:
        status_log.write(f"**Simulation Halted:** Reached max tick limit ({max_sim_ticks}).")
    status_log.update(label=f"Round Robin Simulation Complete. Total Ticks: {tick_count}", state="complete")
    
    end_time = time.time()
    
    # --- 3. Metric Calculation and Results ---
    
    if not completed_requests:
        return {'error': 'No requests completed.'}
        
    total_latency = sum(r['latency'] for r in completed_requests)
    avg_latency = total_latency / len(completed_requests)
    total_processing_work = sum(r['processing_time'] for r in completed_requests)
    
    return {
        'requests_processed': len(completed_requests),
        'avg_latency': float(f"{avg_latency:.6f}"),
        'total_work_done': int(total_processing_work),
        'requests_per_server': [s.total_processed for s in lb.servers],
        'sim_duration': end_time - start_time,
        'final_queue_size': len(lb.request_queue),
        # Removed: 'total_ticks': tick_count
    }


# --- 4. Streamlit UI and Execution ---

def main():
    st.set_page_config(layout="wide", page_title="Round Robin Simulator")

    st.markdown("""
        <style>
            .stApp { background-color: #1f2937; color: white; font-family: 'Inter', sans-serif; }
            h1 { color: #38bdf8; text-align: center; font-size: 3rem; font-weight: 800; }
            .stSlider > div > div:first-child { color: #9ca3af; }
        </style>
        """, unsafe_allow_html=True)
        
    st.markdown("<h1>Round Robin Load Balancer Simulator</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #9ca3af; font-size: 1.25rem;'>Demonstrating Static Scheduling with Variable Workload</p>", unsafe_allow_html=True)
    st.markdown("---")
    
    # --- Configuration ---
    col1, col2 = st.columns(2)
    
    with col1:
        num_servers = st.slider("Number of Servers", min_value=1, max_value=10, value=3, step=1, key='num_servers')
    
    with col2:
        total_requests = st.slider("Total Requests", min_value=10, max_value=100, value=30, step=5, key='total_requests')
        
    server_capacity = 5
    st.info(f"Server Capacity: **{server_capacity}** concurrent requests each. Requests that exceed capacity now wait in a **FIFO Queue**.")
    
    # --- Request Stream Generation ---
    @st.cache_data
    def generate_request_stream(count):
        random.seed(12345) 
        return [
            {'id': i + 1, 'processing_time': random.randint(2, 8)} 
            for i in range(count)
        ]
        
    request_stream = generate_request_stream(total_requests)

    # --- Execution Button ---
    if st.button("Start Round Robin Simulation", type="primary", use_container_width=True):
        
        st.subheader("Live Process Log (Expand to View Background Operations)")
        
        # Run Round Robin only - Use st.status to show background process
        with st.status("Running Round Robin Simulation...", expanded=False) as rr_status_log:
            rr_status_log.write("Initializing Round Robin...")
            rr_results = run_simulation(num_servers, total_requests, server_capacity, request_stream, rr_status_log)
        
        st.success("Round Robin Simulation Complete!")
        
        # --- Results Display ---
        if 'avg_latency' in rr_results:
            st.markdown("---")
            st.markdown("## Simulation Results", unsafe_allow_html=True)

            # Display results in a simplified table
            data = {
                'Metric': ['Requests Processed', 'Avg Latency (s)', 'Total Work Done (Sim Units)', 'Final Queue Size'],
                'Result': [
                    rr_results['requests_processed'],
                    rr_results['avg_latency'],
                    rr_results['total_work_done'],
                    rr_results['final_queue_size'],
                    # Removed: rr_results['total_ticks']
                ]
            }
            df = pd.DataFrame(data).set_index('Metric')
            
            st.dataframe(df, use_container_width=True)
            
            # Display Server Workload Distribution
            st.subheader("Server Workload Distribution")
            workload_data = {
                'Server': [f'Server {i+1}' for i in range(num_servers)],
                'Requests Processed': rr_results['requests_per_server'],
            }
            workload_df = pd.DataFrame(workload_data).set_index('Server')
            
            st.dataframe(workload_df, use_container_width=True)

if __name__ == "__main__":
    main()
