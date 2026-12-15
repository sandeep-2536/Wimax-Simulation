"""Metrics derived only from simulator accounting and recorded packet events."""
import numpy as np

def jain_fairness(values):
    a = np.asarray(list(values), dtype=float)
    return 1.0 if not a.size or np.sum(a*a) == 0 else float(np.sum(a)**2/(len(a)*np.sum(a*a)))

def summarize(bs, config, algorithm):
    d = max(config.duration_s, 1e-12); delays = bs.delay_samples
    by_sub = []
    for sid, ss in bs.subscribers.items():
        sdelays = [x["delay_ms"] for x in bs.transmission_log if x["subscriber_id"] == sid]
        by_sub.append({"subscriber_id":sid,"generated_packets":ss.generated,"transmitted_packets":ss.delivered,
            "dropped_packets":ss.dropped,"remaining_packets":ss.queued_packets(),
            "packet_loss_percent":100*ss.dropped/ss.generated if ss.generated else 0.0,
            "throughput_mbps":ss.delivered_bits/d/1e6,"average_delay_ms":float(np.mean(sdelays)) if sdelays else 0.0,
            "queue_occupancy":ss.queued_packets()})
    by_class=[]
    for kind in ("voice","video","data"):
        generated=sum(1 for x in bs.arrival_log if x["traffic_type"]==kind)
        offered_bits=sum(x["size_bytes"]*8 for x in bs.arrival_log if x["traffic_type"]==kind)
        dropped_bytes=sum(x["size_bytes"] for x in bs.drop_log if x["traffic_type"]==kind)
        remaining_bytes=sum(p.size_bytes for ss in bs.subscribers.values() for p in ss.queues[kind])
        delay=bs.class_delays[kind]
        by_class.append({"traffic_type":kind,"generated_packets":generated,"transmitted_packets":bs.class_delivered[kind],
            "dropped_packets":bs.class_dropped[kind],"remaining_packets":sum(len(s.queues[kind]) for s in bs.subscribers.values()),
            "generated_bytes":offered_bits//8,"transmitted_bytes":bs.class_bits[kind]//8,
            "dropped_bytes":dropped_bytes,"remaining_bytes":remaining_bytes,
            "offered_load_mbps":offered_bits/d/1e6,
            "throughput_mbps":bs.class_bits[kind]/d/1e6,"average_delay_ms":float(np.mean(delay)*1000) if delay else 0.0,
            "packet_loss_percent":100*bs.class_dropped[kind]/generated if generated else 0.0})
    generated=bs.generated; admitted=getattr(bs,"admitted",generated)
    utilization=100*bs.delivered_bits/(config.link_rate_bps*d) if config.link_rate_bps else 0
    waiting=[]
    for sid,ss in bs.subscribers.items():
        oldest=min((p.arrival_time_s for q in ss.queues.values() for p in q),default=None)
        if oldest is not None and (d-oldest)*1000>config.delay_threshold_ms:
            waiting.append(sid)
    service_total=sum(bs.class_delivered.values())
    for row in by_class: row["service_distribution_percent"]=100*row["transmitted_packets"]/service_total if service_total else 0.0
    return {"algorithm":algorithm,"subscribers":config.num_subscribers,"duration_s":d,
        "generated_packets":generated,"generated_bytes":sum(x["size_bytes"] for x in bs.arrival_log),
        "admitted_packets":admitted,"delivered_packets":bs.delivered,"delivered_bytes":bs.delivered_bits//8,
        "transmitted_packets":bs.delivered,"dropped_packets":bs.dropped,"queued_at_end":bs.queued_packets(),
        "offered_load_mbps":sum(x["size_bytes"]*8 for x in bs.arrival_log)/d/1e6,
        "expected_offered_load_mbps":config.expected_offered_mbps_per_subscriber*config.num_subscribers,
        "throughput_mbps":bs.delivered_bits/d/1e6,
        "average_delay_ms":float(np.mean(delays)*1000) if delays else 0.0,
        "p95_delay_ms":float(np.percentile(delays,95)*1000) if delays else 0.0,
        "packet_loss_percent":100*bs.dropped/generated if generated else 0.0,
        "bandwidth_utilization_percent":utilization,
        "jain_fairness":jain_fairness(x["throughput_mbps"] for x in by_sub),
        "max_queue_wait_ms":max((max((d-p.arrival_time_s for q in ss.queues.values() for p in q), default=0) for ss in bs.subscribers.values()), default=0)*1000,
        "starved_subscribers_over_delay_threshold":waiting,
        "packets_exceeding_delay_threshold":sum(1 for x in bs.transmission_log if x["delay_ms"]>config.delay_threshold_ms),
        "per_subscriber":by_sub,"per_traffic_class":by_class}
