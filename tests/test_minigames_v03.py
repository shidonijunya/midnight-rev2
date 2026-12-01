import math
import unittest
from minigames_rules_v03 import setup, apply_action, landing, wind, shoe_score, open_action

class MinigameRulesTests(unittest.TestCase):
    def room(self,g,**cfg):
        return setup(g,["jogador_1","jogador_2"],["Kuro","Andrias"],cfg)
    def action(self,r,role,kind,i,t=100,**kwargs):
        return apply_action(r,role,dict(kind=kind,player=i,**kwargs),now=t,randbelow=lambda n:n-1)
    def test_arm_turn_and_lock(self):
        r=self.room("arm")
        with self.assertRaises(ValueError):
            self.action(r,"jogador_2","roll",1)
        with self.assertRaises(ValueError):
            self.action(r,"mestre","roll",0)
        with self.assertRaises(ValueError):
            self.action(r,"jogador_3","roll",0)
        a=self.action(r,"jogador_1","roll",0)
        self.assertEqual(a["board"]["rolls"],[10,None])
        self.assertEqual(r["board"]["rolls"],[None,None])
        with self.assertRaises(ValueError):
            self.action(a,"jogador_2","roll",1,t=100.4)
        b=self.action(a,"jogador_2","roll",1,t=104)
        self.assertEqual(b["board"]["round"],2)
        self.assertEqual(b["board"]["pos"],0)
    def test_arm_win(self):
        r=self.room("arm",limit=5)
        r=self.action(r,"jogador_1","roll",0)
        r=apply_action(r,"jogador_2",dict(kind="roll",player=1),now=104,randbelow=lambda n:0)
        self.assertEqual(r["board"]["winner"],0)
    def test_axe_alternation_and_sudden_death(self):
        r=self.room("axe",attempts=3)
        for i in range(6):
            r=self.action(r,r["roles"][i%2],"roll",i%2,t=100+i*5)
        self.assertIsNone(r["board"]["winner"])
        self.assertEqual([len(a) for a in r["board"]["shots"]],[3,3])
        self.assertEqual(r["board"]["shots"][0][0]["x"],690)
        r=self.action(r,"jogador_1","roll",0,t=130)
        r=apply_action(r,"jogador_2",dict(kind="roll",player=1),now=135,randbelow=lambda n:0)
        self.assertEqual(r["board"]["winner"],0)
    def test_shoe_physics_and_round(self):
        r=self.room("shoe")
        self.assertLess(landing(.72,0,0,0)["dist"],.1)
        self.assertGreater(landing(.2,0,0,0)["dist"],1)
        for i in range(4):
            r=self.action(r,r["roles"][i%2],"throw",i%2,t=100+i*3,power=.72,x=0,y=0)
        self.assertTrue(r["board"]["complete"])
        self.assertEqual([len(a) for a in r["board"]["shots"]],[2,2])
        r=self.action(r,"mestre","next",0,t=115)
        self.assertEqual(r["board"]["round"],2)
        self.assertEqual(r["board"]["shots"],[[],[]])
    def test_shoe_invalid(self):
        r=self.room("shoe")
        for p in [float("nan"),float("inf"),-1,1.1]:
            with self.assertRaises(ValueError):
                self.action(r,"jogador_1","throw",0,power=p,x=0,y=0)
    def test_ring_scoring(self):
        def h(d,ring=False): return dict(dist=d,ringer=ring)
        self.assertEqual(shoe_score([[h(.1,True),h(.2,True)],[h(1),h(2)]]),[6,0])
        self.assertEqual(shoe_score([[h(.1,True),h(1)],[h(.2,True),h(2)]]),[0,0])
        self.assertEqual(shoe_score([[h(.5),h(.6)],[h(1),h(2)]]),[2,0])
    def test_open_table_names_settings_and_turns(self):
        r=self.room("arm")
        r=open_action(r,{"kind":"rename","player":0,"name":"Feng"},now=100)
        r=open_action(r,{"kind":"rename","player":1,"name":"Visitante"},now=100)
        self.assertEqual(r["names"],["Feng","Visitante"])
        r=open_action(r,{"kind":"setting","key":"faces","value":6},now=100)
        self.assertEqual(r["settings"]["faces"],6)
        with self.assertRaises(ValueError):
            open_action(r,{"kind":"roll","player":1},now=100)
        r=open_action(r,{"kind":"roll","player":0},now=100,randbelow=lambda n:n-1)
        with self.assertRaises(ValueError):
            open_action(r,{"kind":"reset"},now=100.4)
        with self.assertRaises(ValueError):
            open_action(r,{"kind":"setting","key":"faces","value":10},now=104)
        r=open_action(r,{"kind":"roll","player":1},now=104,randbelow=lambda n:n-1)
        r=open_action(r,{"kind":"switch","game":"axe"},now=108)
        self.assertEqual(r["game"],"axe")
        self.assertEqual(r["names"],["Feng","Visitante"])
        self.assertEqual(r["board"]["shots"],[[],[]])
        r=open_action(r,{"kind":"roll","player":0},now=109,randbelow=lambda n:n-1)
        self.assertEqual(r["board"]["turn"],1)
        r=open_action(r,{"kind":"reset"},now=114)
        self.assertEqual(r["board"]["turn"],0)
        self.assertEqual(r["board"]["shots"],[[],[]])
if __name__=="__main__": unittest.main()
