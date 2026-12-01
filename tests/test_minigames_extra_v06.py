import unittest
from minigames_rules_v03 import setup, open_action
from minigames_extra_v06 import rank_hand, aim_target, skill_score

class ExtraGamesTests(unittest.TestCase):
    def room(self,g):return setup(g,["jogador_1","jogador_2"],["Azul","Vermelho"],{})
    def act(self,r,kind,player,t=100,roll=5,**a):
        return open_action(r,dict(kind=kind,player=player,**a),now=t,randbelow=lambda n:min(roll,n-1))
    def test_bow(self):
        r=self.room("bow")
        x,y=aim_target(0,0,.5)
        r=self.act(r,"skill",0,x=x,y=y,phase=.5)
        self.assertEqual(r["board"]["scores"],[10,0])
        self.assertEqual(r["board"]["turn"],1)
        with self.assertRaises(ValueError):self.act(r,"skill",0,t=102,x=.5,y=.5,phase=.5)
    def test_forge(self):
        p,_=skill_score("forge",dict(power=.62,x=.25),0,0)
        self.assertEqual(p,100)
        with self.assertRaises(ValueError):skill_score("forge",dict(power=float("nan"),x=.25),0,0)
    def test_strength(self):
        r=self.room("strength")
        for j in range(6):
            r=self.act(r,"skill",j%2,t=100+j*2,power=1 if j%2==0 else .5,precision=.5)
        self.assertEqual(r["board"]["scores"],[100,50])
        self.assertEqual(r["board"]["winner"],0)
    def test_poker(self):
        self.assertGreater(rank_hand([6]*5),rank_hand([6,6,6,6,1]))
        self.assertGreater(rank_hand([2,3,4,5,6]),rank_hand([1,2,3,4,5]))
        r=self.room("poker")
        for t in (100,110):
            r=self.act(r,"roll",0,t=t,roll=5)
            with self.assertRaises(ValueError):self.act(r,"reroll",0,t=t+2,indices=[0,0])
            r=self.act(r,"reroll",0,t=t+2,indices=[])
            r=self.act(r,"roll",1,t=t+4,roll=0)
            r=self.act(r,"reroll",1,t=t+6,indices=[])
            if t==100:r=self.act(r,"next",1,t=t+8)
        self.assertEqual(r["board"]["winner"],0)
        self.assertEqual(r["board"]["scores"],[2,0])
    def test_drink(self):
        r=self.room("drink")
        for j in range(4):r=self.act(r,"roll",j%2,t=100+j*2,roll=0 if j%2 else 19)
        self.assertEqual(r["board"]["fails"],[0,2])
        self.assertEqual(r["board"]["winner"],0)
    def test_switch_and_reset(self):
        r=self.room("arm")
        for g in ("bow","forge","poker","drink","strength","shoe"):
            r=open_action(r,dict(kind="switch",game=g),now=100)
            self.assertEqual(r["game"],g)
            r=open_action(r,dict(kind="reset"),now=100)
            self.assertEqual(r["board"]["winner"],None)
