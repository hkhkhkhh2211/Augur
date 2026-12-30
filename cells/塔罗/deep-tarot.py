# -*- coding: utf-8 -*-
# 元素→象征半层仅补3张：权杖=火/意志，圣杯=水/感情，宝剑=风/思辨；其余未逐牌补全
import json, sys, os
SUITS={"权杖":"火","圣杯":"水","宝剑":"风","星币":"土"}
EN2CN={"Fire":"火","Water":"水","Air":"风","Earth":"土"}
CN2EN={"火":"Fire","水":"Water","风":"Air","土":"Earth"}
COURT=("侍从","骑士","王后","国王")
def suit(n):
    for k in SUITS:
        if n.startswith(k): return k
    return None
def load_major_elem():
    for p in [os.path.join(os.path.dirname(os.path.abspath(__file__)),"tarot_unified.json"),
              r"D:\讨论专区\.botharness\divination-single-door\candidate\sandbox\divination-kit\塔罗\tarot_unified.json"]:
        if os.path.exists(p):
            try:
                j=json.load(open(p,encoding="utf-8"))
                return {c["id"]:EN2CN.get(c.get("element"),"") for c in j.get("牌",[])}
            except Exception: pass
    return {}
def elem_of(x, maj):
    s=suit(x["name_cn"])
    if s: return SUITS[s]
    return maj.get(x.get("card_id"),"") or ""
def rel(e1,e2):
    if not e1 or not e2: return None
    if e1==e2: return ("互相放大","同元素叠加：两张都在同一层加码，事情吵到顶/推到满。")
    if (e1,e2) in {("火","水"),("水","火")}: return ("相克","火遇水：行动浇灭感受，相邻这两张谁也出不全力，互相抵消。")
    if (e1,e2) in {("风","土"),("土","风")}: return ("相克","风遇土：道理压住现实，相邻这两张谁也出不全力，互相抵消。")
    if (e1,e2) in {("土","水"),("水","土"),("火","风"),("风","火")}: return ("相亲","一方给感受一方给落点：相邻两张互相借力。")
    return ("中性","两元素各走各的，不放大也不抵消。")
def court_stand(n,o):
    role=n[2:]
    s={"侍从":"新手/消息，牌面人物多半侧身站着，看的是刚起步那一步。",
       "骑士":"冲出去的人，正在动、还没到，看方向不看结果。",
       "王后":"内收的掌权者，坐着、面朝内，力量在稳不在攻。",
       "国王":"外放的掌权者，正面坐着，力量在定调不在动。"}.get(role,"宫廷人物")
    return role+s+("（逆位＝这股力没出口，压回自己身上）" if o=="逆" else "（正位＝这股力有出口）")
def main(p):
    d=json.load(open(p,encoding="utf-8")); ps=d["positions"]; sp=d.get("spread_name","")
    maj=load_major_elem(); n=len(ps)
    major=[x for x in ps if not suit(x["name_cn"])]
    suitcnt={k:0 for k in SUITS}
    for x in ps:
        s=suit(x["name_cn"])
        if s: suitcnt[s]+=1
    print("大牌%d张/权杖%d/圣杯%d/宝剑%d/星币%d"%(len(major),suitcnt["权杖"],suitcnt["圣杯"],suitcnt["宝剑"],suitcnt["星币"]))
    for s in SUITS:
        if suitcnt[s]==0: print("缺席："+s)
    for x in ps: print("%d %s %s"%(x["position"],x["name_cn"],x["orientation"]))
    # 相邻元素尊贵
    for a,b in zip(ps,ps[1:]):
        e1,e2=elem_of(a,maj),elem_of(b,maj)
        if not e1 or not e2:
            print("相邻%d-%d %s+%s 元素未载入，略"%(a["position"],b["position"],a["name_cn"],b["name_cn"])); continue
        k,t=rel(e1,e2)
        print("相邻%d-%d %s(%s)+%s(%s) → %s：%s"%(a["position"],b["position"],a["name_cn"],e1,b["name_cn"],e2,k,t))
    # 对面拉扯
    pairs=[(1,4),(2,3)] if sp=="tarot_cross_five" or n==5 else ([(1,2)] if n==7 else [])
    idx={x["position"]:x for x in ps}
    for i,j in pairs:
        if i in idx and j in idx:
            a,b=idx[i],idx[j]
            print("对面%d↔%d %s+%s → 拉扯（不是互补）：两格互相消耗，%s与%s各牵一边，谁也推不动谁。"%(i,j,a["name_cn"],b["name_cn"],a["name_cn"],b["name_cn"]))
    # 大牌为什么 / 小牌怎么做
    found=False
    for a,b in zip(ps,ps[1:]):
        am,bm=not suit(a["name_cn"]),not suit(b["name_cn"])
        if am!=bm:
            M,B=(a,b) if am else (b,a)
            print("大牌·为什么：%s（%s%s）是这件事的力和方向；小牌·怎么做：%s（%s%s）是同一天里的具体形状与动作。"%(M["name_cn"],elem_of(M,maj),M["orientation"],B["name_cn"],elem_of(B,maj),B["orientation"])); found=True
    if not found:
        print("大牌·为什么：本盘共%d张大牌（%s），无相邻小牌可配对；小牌·怎么做：略。"%(len(major),"、".join(x["name_cn"] for x in major) or "无"))
    # 宫廷牌
    cnt=0
    for x in ps:
        if len(x["name_cn"])>=2 and x["name_cn"][2:] in COURT:
            print("宫廷 %s %s：人在牌里怎么站：%s"%(x["name_cn"],x["orientation"],court_stand(x["name_cn"],x["orientation"]))); cnt+=1
    if cnt==0: print("宫廷：本盘无宫廷牌。")
if __name__=="__main__": main(sys.argv[1])


