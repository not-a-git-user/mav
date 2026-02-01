# MAV2 Dashboard

This project implements a real-time dashboard for monitoring semantic anomalies in an EV CAN bus.

## Running the Project

1. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

2. **Run the CAN bus simulator:**

   Open three separate terminals and run the following commands:

   * **Terminal 1: Run the detector**
     ```bash
     python canBus/detector.py canBus/valid_ids.json
     ```

   * **Terminal 2: Run the authorized nodes**
     ```bash
     python canBus/authorized_nodes.py
     ```
   
   * **Terminal 3: Run the unauthorized nodes (optional)**
     ```bash
     python canBus/unauthorized_node.py --unauth_id
     ```

3. **Run the dashboard:**

   ```bash
   python main.py
   ```

   The dashboard will be available at [http://127.0.0.1:8051](http://127.0.0.1:8051).
