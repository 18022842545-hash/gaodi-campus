"""Soft striped polo, five fingers, gathered track pants and low-top sneakers."""
from sportswear import tracks,court
from polo import top
from soft_hand import hand

def build(m,uid):
 white='dcd8e6'
 navy='34385a';red='c92343'
 begin=len(m.data)
 top(m,navy,red,white)
 from closure import neckline
 neckline(m,begin)
 m.ball('Pants / hips',(0,.012,.458),(.285,.217,.159),'333f62',0,.77,44,24)
 for s in [-1,1]:
  b=4 if s<0 else 7;arm=10 if s<0 else 13
  tracks(m,s,b)
  court(m,s,b+2)
  hand(m,s,arm+2)
