"""Frame-based MAC simulator with timestamped arrivals and packet-level event logs."""
from .base_station import BaseStation
from .traffic_generator import TrafficGenerator
from .metrics import summarize

def generate_trace(config):
    """Create one immutable arrival trace; reuse it to compare schedulers."""
    gen = TrafficGenerator(config, config.seed)
    trace = []
    for frame in range(config.number_of_frames):
        start = frame * config.frame_duration_s
        trace.extend(gen.generate_frame(start, config.frame_duration_s, config.num_subscribers))
    return sorted(trace, key=lambda p: (p.arrival_time_s, p.packet_id))

def run_simulation(config, scheduler, trace=None):
    kinds = ("voice", "video", "data")
    bs = BaseStation(config.num_subscribers, kinds, config.queue_limit_packets_per_ss)
    trace = generate_trace(config) if trace is None else trace
    idx = 0
    bs.transmission_log, bs.drop_log, bs.queue_history, bs.arrival_log = [], [], [], []
    bs.class_delivered = {k: 0 for k in kinds}; bs.class_bits = {k: 0 for k in kinds}
    bs.class_dropped = {k: 0 for k in kinds}; bs.class_delays = {k: [] for k in kinds}
    bs.admitted = 0
    for frame in range(config.number_of_frames):
        start = frame * config.frame_duration_s; end = start + config.frame_duration_s
        now = start; spent = 0
        while now < end - 1e-15:
            while idx < len(trace) and trace[idx].arrival_time_s <= now + 1e-15:
                p = trace[idx]; idx += 1
                accepted = bs.add_packet(p)
                bs.arrival_log.append({"time_s": p.arrival_time_s, "packet_id": p.packet_id,
                    "subscriber_id": p.subscriber_id, "traffic_type": p.traffic_type,
                    "size_bytes": p.size_bytes, "admitted": accepted,
                    "queue_length_after":bs.queued_packets(),
                    "subscriber_queue_after":bs.subscribers[p.subscriber_id].queued_packets()})
                if accepted: bs.admitted += 1
                else: bs.class_dropped[p.traffic_type] += 1; bs.drop_log.append({"time_s":p.arrival_time_s,"packet_id":p.packet_id,"subscriber_id":p.subscriber_id,"traffic_type":p.traffic_type,"size_bytes":p.size_bytes,"reason":"queue overflow"})
            remaining = config.frame_capacity_bits - spent
            packet = scheduler.select(bs, remaining)
            if packet is None:
                if idx < len(trace) and trace[idx].arrival_time_s < end:
                    now = max(now, trace[idx].arrival_time_s)
                    continue
                break
            ss = bs.subscribers[packet.subscriber_id]; before = ss.queued_packets() + 1
            tx_start = max(now, packet.arrival_time_s)
            tx_end = tx_start + packet.size_bits / config.link_rate_bps
            if tx_end > end + 1e-15:
                ss.push_front(packet)
                # Packet remains queued for the next frame; do not spin.
                break
            spent += packet.size_bits; now = tx_end
            delay = bs.deliver(packet, tx_end)
            bs.class_delivered[packet.traffic_type] += 1
            bs.class_bits[packet.traffic_type] += packet.size_bits
            bs.class_delays[packet.traffic_type].append(delay)
            bs.transmission_log.append({"frame":frame,"time_s":tx_start,"tx_end_s":tx_end,
                "subscriber_id":packet.subscriber_id,"traffic_type":packet.traffic_type,
                "packet_id":packet.packet_id,"size_bytes":packet.size_bytes,
                "decision":scheduler.last_decision,"scheduler":scheduler.name,"remaining_frame_bits":config.frame_capacity_bits-spent,
                "queue_before":before,"queue_after":ss.queued_packets(),"delay_ms":delay*1000})
        bs.queue_history.append({"time_s":end,"voice":sum(len(s.queues['voice']) for s in bs.subscribers.values()),
            "video":sum(len(s.queues['video']) for s in bs.subscribers.values()),
            "data":sum(len(s.queues['data']) for s in bs.subscribers.values())})
    bs.remaining_backlog = bs.queued_packets()
    result = summarize(bs, config, scheduler.name)
    bs.result = result
    return result, bs
