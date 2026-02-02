<h1 align="center">⚡ Load Balancer Simulation & Scheduling Analysis</h1>

<p align="center">
  A Streamlit-based Distributed Systems Simulator to compare  
  <b>Round Robin</b> vs <b>Least Connections</b> load balancing algorithms.
</p>

---

## 🚀 Project Overview

Load balancing plays a vital role in **distributed systems** by improving:

✅ Performance  
✅ Scalability  
✅ Response Time  
✅ Resource Utilization  

This project simulates request scheduling across multiple backend servers and evaluates two popular algorithms:

- 🔵 **Round Robin (RR)** — Static Scheduling  
- 🟢 **Least Connections (LC)** — Dynamic Scheduling  

It also includes a **FIFO Queue system** when server capacity is exceeded.

---

## ✨ Key Features

✅ Multi-server simulation environment  
✅ Round Robin vs Least Connections comparison  
✅ Server capacity constraints handling  
✅ FIFO Queue when servers are overloaded  
✅ Real-time progress tracking in Streamlit UI  
✅ Latency + Workload metrics analysis  
✅ Server workload distribution visualization  

---

## 🛠️ Tech Stack

| Technology | Usage |
|-----------|--------|
| **Python** | Core simulation logic |
| **Streamlit** | Interactive web dashboard |
| **Pandas** | Metrics + Data analysis |
| **Scheduling Algorithms** | RR & Least Connections |
| **Queue Management** | FIFO request buffer |

---

## ⚙️ Algorithms Implemented

### 🔵 Round Robin (RR)
Requests are distributed sequentially across servers without considering load.

✔ Simple  
❌ Can overload servers under burst traffic  

---

### 🟢 Least Connections (LC)
Each request is assigned to the server with the **least active connections**.

✔ Dynamic  
✔ Reduces bottlenecks  
✔ Better latency performance  

---

## 📊 Metrics Evaluated

- ✅ Requests Processed  
- ✅ Average Latency per Request  
- ✅ Total Work Done (Simulated Units)  
- ✅ Final Queue Size  
- ✅ Requests Handled Per Server  

---

## 📂 Project Structure

```bash
load-balancer-simulator/
│
├── app.py              # Main Streamlit simulator
├── README.md           # Documentation
└── requirements.txt    # Dependencies (optional)
