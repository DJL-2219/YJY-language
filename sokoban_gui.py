"""Tk front end for the functions in sokoban.yjy."""
from pathlib import Path
import tkinter as tk

from solver import solve
from yjy import Interpreter, Parser

BG, PANEL, INK, MUTED = "#101827", "#202e45", "#f4f8ff", "#a4b7d0"
MINT = "#65ebc0"
ARROWS = {"up": "w", "left": "a", "down": "s", "right": "d"}


class Game:
    def __init__(self, root):
        source = Path(__file__).with_name("sokoban.yjy").read_text(encoding="utf-8-sig")
        program = Parser(source).program()
        self.vm = Interpreter()
        self.vm.run([n for n in program if n.kind == "fn"])
        self.timer = None
        self.search = None
        self.path = ""
        root.title("YJY  ·  推箱子")
        root.resizable(False, False)
        self.c = tk.Canvas(root, width=806, height=626, bg=BG, highlightthickness=0)
        self.c.pack()
        root.bind("<KeyPress>", lambda e: self.action(e.keysym.lower()))
        self.action("1")

    def call(self, name, *args):
        return self.vm.call(name, args, self.vm.functions[name][1][0])

    def advance(self):
        self.timer = None
        if self.search is not None:
            try:
                count = next(self.search)
            except StopIteration as result:
                self.search = None
                self.path = result.value
                if not self.path:
                    self.render("当前局面无解，请撤销或重开")
                    return
            else:
                self.c.itemconfigure("status", text=f"BFS 搜索中 · 已检查 {count:,} 个局面")
                self.timer = self.c.after(1, self.advance)
                return
        key, self.path = self.path[0], self.path[1:]
        self.action(key, automatic=True)
        if self.path and not self.won:
            self.timer = self.c.after(220, self.advance)

    def action(self, key, automatic=False):
        key = ARROWS.get(key, key)
        message = ""
        if key in ("q", "escape"):
            self.c.master.destroy()
            return
        if key not in ("0","1","2","3","r","u","w","a","s","d","b"):
            return
        if not automatic and self.timer is not None:
            self.c.after_cancel(self.timer)
            self.timer = self.search = None
            self.path = ""
            if key == "b":
                self.render("已停止演示，可继续手动操作")
                return
        if key == "b" and not self.won:
            self.search = solve(self.board, self.state)
            self.render("正在计算最短路径…")
            self.timer = self.c.after(1, self.advance)
            return
        if key in ("0","1","2","3"):
            self.level = key
            self.board = self.call("tutorial" if key == "0" else "level" + key)
            key = "r"
        if key == "r":
            self.state = self.board["start"]
            self.history = []
        elif key == "u":
            if self.history:
                self.state = self.history.pop()
            else:
                message = "还没有可以撤销的移动"
        elif key in ("w", "a", "s", "d") and not self.won:
            new = self.call("tryMove", self.board, self.state, self.call("directionFor", key))
            if new is self.state:
                message = "前方受阻，换个方向试试"
            else:
                self.history.append(self.state)
                self.state = new
        else:
            return
        self.won = self.call("won", self.board, self.state)
        self.render(message)

    def rect(self, x, y, w, h, color, radius=0, **options):
        if radius:
            r = radius
            return self.c.create_polygon(
                x+r,y, x+w-r,y, x+w,y, x+w,y+r, x+w,y+h-r, x+w,y+h,
                x+w-r,y+h, x+r,y+h, x,y+h, x,y+h-r, x,y+r, x,y,
                smooth=True, fill=color, **options)
        return self.c.create_rectangle(x,y,x+w,y+h,fill=color,outline="",**options)

    def label(self, x, y, value, size=15, color=INK, anchor="center", **opts):
        self.c.create_text(x,y,text=value,fill=color,anchor=anchor,
                           font=("Microsoft YaHei UI",-size,"bold"), **opts)

    def button(self, x, y, w, caption, key):
        tag = "key_" + key
        face = self.rect(x,y,w,46,"#334762",10,tags=tag)
        self.label(x+w/2,y+22,caption,20 if w < 60 else 15,tags=tag)
        def hover(active):
            self.c.configure(cursor="hand2" if active else "")
            self.c.itemconfigure(face,fill="#496789" if active else "#334762")
        self.c.tag_bind(tag,"<Enter>",lambda e: hover(True))
        self.c.tag_bind(tag,"<Leave>",lambda e: hover(False))
        self.c.tag_bind(tag,"<Button-1>",lambda e: self.action(key))

    def tile(self, x, y, symbol):
        def block(a,b,w,h,color,r=0):
            self.rect(x+a,y+b,w,h,color,r)
        if symbol == "#":
            block(1,1,66,66,"#25334a",8)
            block(1,1,66,58,"#566e8d",8)
            block(6,4,56,4,"#7891af",2)
            block(10,47,8,4,"#425978")
            return
        block(1,1,66,66,"#d5e3e6",5)
        block(7,8,4,4,"#bfced5")
        if symbol in ".+*":
            for r,color in [(20,"#139f88"),(15,"#d5e3e6"),(8,"#139f88")]:
                self.c.create_oval(x+34-r,y+34-r,x+34+r,y+34+r,fill=color,outline="")
        if symbol in "$*":
            done = symbol == "*"
            edge,wood,light = ("#126653","#25ae87",MINT) if done else ("#83431e","#da782c","#ffbf59")
            block(5,6,58,58,edge,7)
            block(8,8,52,50,light,5)
            block(14,14,40,38,wood)
            if done:
                self.c.create_line(x+20,y+33,x+30,y+43,x+49,y+22,width=6,fill="white")
            else:
                for a,b in [(16,52),(52,16)]:
                    self.c.create_line(x+a,y+16,x+b,y+50,width=6,fill=light)
            for a in (10,55):
                for b in (10,53):
                    block(a,b,3,3,edge)
        if symbol in "@+":
            block(14,48,40,12,"#192c46",5)
            block(20,35,28,19,"#4285ed",6)
            block(32,6,4,10,BG)
            block(29,3,10,8,"#ff805d",4)
            block(8,14,52,33,"#264675",10)
            block(10,12,48,31,"#fafcff",9)
            block(15,18,38,21,BG,8)
            for a in (23,39):
                block(a,23,6,10,MINT,3)

    def render(self, message):
        self.c.delete("all")
        self.c.configure(cursor="")
        self.label(30,48,"推箱子",32,INK,"w")
        self.label(151,52,"YJY   /   SOKOBAN",14,MINT,"w")
        for i, name in enumerate(("教学", "迂回仓库", "交错迷宫", "极限调度")):
            x = 310 + i * 119
            self.button(x,26,109,f"{i}  {name}",str(i))
            if self.level == str(i):
                self.rect(x+16,76,77,3,MINT)

        frame = self.rect(24,94,496,428,PANEL,16)
        width, height = self.board["width"], self.board["height"]
        size = min(476 / width, 408 / height)
        left, top = 272 - width*size/2, 308 - height*size/2
        for row in range(height):
            for col in range(width):
                tile = self.call("tile",self.board,self.state,dict(x=col,y=row))
                self.tile(68*col,68*row,tile)
        items = self.c.find_all()
        for item in items[items.index(frame)+1:]:
            self.c.scale(item,0,0,size/68,size/68)
            self.c.move(item,left,top)
        self.rect(540,94,242,428,PANEL,16)
        count = sum(box in self.board["goals"] for box in self.state["boxes"])
        for x,title,value in [(604,"移动步数",len(self.history)),(718,"箱子到位",f"{count} / {len(self.board['goals'])}")]:
            self.label(x,126,title,14,MUTED)
            self.label(x,162,value,27,MINT)
        self.rect(560,197,202,1,"#374862")
        self.label(661,227,"方向键  /  W A S D",15,MUTED)
        for i,key in enumerate("wasd"):
            self.button([634,573,634,695][i],252 if i==0 else 305,54,"↑←↓→"[i],key)
        self.button(560,389,202,"撤销    U","u")
        self.button(560,448,202,"再玩一次    R" if self.won else "重新开始    R","r")
        if self.won:
            message = f"通关成功！共走了 {len(self.history)} 步"
        if self.won and self.level != "3":
            self.button(540,543,242,"进入下一关",str(int(self.level)+1))
        elif self.won:
            self.button(540,543,242,"返回第一关","1")
        else:
            busy = self.search is not None or self.path
            self.button(540,543,242,"停止    B" if busy else "BFS 自动求解    B","b")
            if self.path:
                message = f"自动演示中 · 剩余 {len(self.path)} 步"
        self.label(32,555,message or "把所有木箱推到绿色圆环上",15,MINT if self.won else INK,"w",tags="status")
        self.label(32,586,"0–3  切换关卡     ·     Esc  退出",13,MUTED,"w")


if __name__ == "__main__":
    window = tk.Tk()
    Game(window)
    window.mainloop()
