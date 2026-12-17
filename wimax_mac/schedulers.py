"""Whole-packet downlink schedulers. Each selection is deterministic for a trace."""
class BaseScheduler:
    name = "Base"
    last_decision = ""
    def select(self, base_station, remaining_bits):
        raise NotImplementedError
    @staticmethod
    def candidates(base_station, remaining_bits):
        return [(sid, kind, q[0]) for sid, ss in base_station.subscribers.items()
                for kind, q in ss.queues.items() if q and q[0].size_bits <= remaining_bits]
    @staticmethod
    def pop(base_station, candidate):
        sid, kind, packet = candidate
        return base_station.subscribers[sid].pop_packet(kind)

class FCFSScheduler(BaseScheduler):
    name = "FCFS"
    def select(self, bs, bits):
        c = self.candidates(bs, bits)
        if not c: return None
        chosen=min(c, key=lambda x: (x[2].arrival_time_s, x[2].packet_id))
        self.last_decision=f"Oldest eligible head; arrival={chosen[2].arrival_time_s:.6f}s"
        return self.pop(bs, chosen)

class RoundRobinScheduler(BaseScheduler):
    name = "Round Robin"
    def __init__(self): self.cursor = 0
    def select(self, bs, bits):
        c = self.candidates(bs, bits)
        if not c: return None
        sids = sorted({x[0] for x in c})
        pointer=self.cursor
        sid = next((s for s in sids if s >= pointer), sids[0])
        chosen = min((x for x in c if x[0] == sid), key=lambda x: (x[2].arrival_time_s, x[2].packet_id))
        self.cursor = (sid + 1) % max(1, len(bs.subscribers))
        self.last_decision=f"Subscriber RR pointer {pointer} selected SS {sid}; next pointer {self.cursor}"
        return self.pop(bs, chosen)

class PriorityScheduler(BaseScheduler):
    name = "Strict Priority"
    def __init__(self): self.last = {}
    def select(self, bs, bits):
        c = self.candidates(bs, bits)
        if not c: return None
        pri = max(x[2].priority for x in c)
        group = sorted((x for x in c if x[2].priority == pri), key=lambda x: x[0])
        sid = next((x[0] for x in group if x[0] > self.last.get(pri, -1)), group[0][0])
        chosen = min((x for x in group if x[0] == sid), key=lambda x: (x[2].arrival_time_s, x[2].packet_id))
        self.last[pri] = sid
        self.last_decision=f"Strict priority {pri} selected SS {sid}; {len(group)} eligible subscriber/class heads at this priority"
        return self.pop(bs, chosen)

class WeightedPriorityScheduler(BaseScheduler):
    """Smooth weighted round robin across classes, with fair subscriber ties."""
    name = "Weighted Priority"
    def __init__(self, weights=None):
        self.weights = weights or {"voice": 5, "video": 3, "data": 1}
        self.credit = {k: 0 for k in self.weights}; self.last_sid = {}
    def select(self, bs, bits):
        c = self.candidates(bs, bits)
        if not c: return None
        active = {x[1] for x in c}; total = sum(self.weights.get(k, 1) for k in active)
        for k in active: self.credit[k] += self.weights.get(k, 1)
        kind = max(active, key=lambda k: (self.credit[k], -("voice", "video", "data").index(k)))
        self.credit[kind] -= total
        group = sorted((x for x in c if x[1] == kind), key=lambda x: x[0])
        sid = next((x[0] for x in group if x[0] > self.last_sid.get(kind, -1)), group[0][0])
        chosen = min((x for x in group if x[0] == sid), key=lambda x: x[2].arrival_time_s)
        self.last_sid[kind] = sid
        self.last_decision=f"Weighted class {kind} (weight {self.weights.get(kind,1)}) selected SS {sid}; class credits {self.credit}"
        return self.pop(bs, chosen)
