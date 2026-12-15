import unittest
from wimax_mac.base_station import BaseStation
from wimax_mac.packet import Packet
from wimax_mac.schedulers import FIFOScheduler, RoundRobinScheduler, PriorityScheduler, WeightedPriorityScheduler

def fill(bs, sid, kind, count=20, priority=1):
    for i in range(count):
        bs.add_packet(Packet(i + sid*1000, sid, kind, 1, float(i)/10000, priority, float(i)/10000))

class SchedulerTests(unittest.TestCase):
    def test_fifo_oldest_eligible_head(self):
        bs=BaseStation(2,('voice','data'),100)
        bs.add_packet(Packet(1,0,'data',1,.1,1,.1));bs.add_packet(Packet(2,1,'voice',1,.05,3,.05))
        self.assertEqual(FIFOScheduler().select(bs,8).packet_id,2)

    def test_round_robin_rotates_subscribers(self):
        bs=BaseStation(3,('data',),100)
        for sid in range(3): fill(bs,sid,'data')
        sched=RoundRobinScheduler()
        self.assertEqual([sched.select(bs,8).subscriber_id for _ in range(6)],[0,1,2,0,1,2])

    def test_strict_priority_uses_highest_class(self):
        bs=BaseStation(2,('voice','data'),100)
        bs.add_packet(Packet(1,0,'data',1,0,1,0));bs.add_packet(Packet(2,1,'voice',1,.1,3,.1))
        self.assertEqual(PriorityScheduler().select(bs,8).traffic_type,'voice')

    def test_weighted_priority_tracks_configured_service_ratio(self):
        bs=BaseStation(1,('voice','video','data'),1000)
        for kind,priority in [('voice',3),('video',2),('data',1)]: fill(bs,0,kind,100,priority)
        sched=WeightedPriorityScheduler({'voice':5,'video':3,'data':1})
        counts={'voice':0,'video':0,'data':0}
        for _ in range(90): counts[sched.select(bs,8).traffic_type]+=1
        self.assertEqual(counts,{'voice':50,'video':30,'data':10})

if __name__=='__main__': unittest.main()
