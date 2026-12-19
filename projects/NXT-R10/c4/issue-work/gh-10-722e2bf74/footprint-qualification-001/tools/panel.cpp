// 2-layer negotiated rip-up. All units mm except grid indices and scores.
#include<bits/stdc++.h>
using namespace std;
constexpr int S=20,W=100*S,H=70*S,A=W*H;
struct Pt{double x,y;int l;};
struct Ob{int n,l;double x,y,u,v,r;bool pad;};
vector<Ob>pads,tracks[512]; vector<Pt>pins[512],routes[512];string nm[512];bool soft[512];
int obs[A*3],cost[A*2],prevp[A*2],hist[A*3],attempt[512];
int L(int i){return i/A;} int X(int i){return i%W;} int Y(int i){return i%A/W;}
Pt point(int i){return {X(i)*1./S,Y(i)*1./S,L(i)};}
int indexof(Pt p){return int(round(p.x*S))+W*int(round(p.y*S))+A*(p.l%2);}
double sq(double x){return x*x;}
void paint(Ob o,int cur){
 bool mine=o.n==cur;
 double ax=o.x,ay=o.y,bx=o.u,by=o.v,dx=bx-ax,dy=by-ay,rr=o.r;
 double len=max(1e-20,dx*dx+dy*dy);
 int left=max(0,int((min(ax,bx)-rr-.55)*S)),right=min(W-1,int((max(ax,bx)+rr+.55)*S));
 for(int y=max(0,int((min(ay,by)-rr-.55)*S));y<=min(H-1,int((max(ay,by)+rr+.55)*S));y++){
 double yy=double(y)/S;
 int lo=left,hi=right;
 if(!o.pad&&abs(dx)>1&&abs(dy)>1&&abs(dx/dy)<1.1){double cx=ax+(yy-ay)*dx/dy;lo=max(lo,int((cx-1.3)*S));hi=min(hi,int((cx+1.3)*S));}
 for(int x=lo;x<=hi;x++){
 double xx=double(x)/S,t=clamp(((xx-ax)*dx+(yy-ay)*dy)/len,0.,1.);
 double d=o.pad?sq(max({ax-xx,xx-bx,0.}))+sq(max({ay-yy,yy-by,0.})):sq(xx-ax-t*dx)+sq(yy-ay-t*dy);
 int id=x+W*y;
 auto mark=[&](int i){int &z=obs[i];if(o.pad||!soft[o.n])z=-1;else if(z>=0)z=(z==0||z==o.n)?o.n:-1;};
 if(!mine&&d<sq(rr+.3015)){if(o.l!=1)mark(id);if(o.l!=0)mark(id+A);}
 if(d<sq(rr+.5001))mark(id+2*A);
 }}}
struct Entry{int f,g,i;bool operator<(Entry b)const{return f>b.f||(f==b.f&&g<b.g);}};
deque<int>q;set<int>changed;
bool route(int n,int via,int power){
 changed.insert(n);tracks[n].clear();routes[n].clear();
 memset(obs,0,sizeof obs);
 for(auto o:pads)paint(o,n);
 for(auto &os:tracks)for(auto o:os)paint(o,n);
 fill(cost,cost+A*2,INT_MAX);
 priority_queue<Entry>pq;
 auto a=pins[n][0],b=pins[n][1];if(a.l==2)swap(a,b);
 int src=indexof(a),dst=indexof(b);
 auto init=[&](int i){cost[i]=0;prevp[i]=-1;pq.push({0,0,i});};
 init(src);if(a.l==2)init(src+A);
 int ds[]={1,W+1,W,W-1,-1,-W-1,-W,-W+1};int last=-1;
 while(!pq.empty()){
 auto [f,g,i]=pq.top();pq.pop();if(g!=cost[i])continue;
 if(i==dst||(b.l==2&&i%A==dst%A)){last=i;break;}
 for(int k=0;k<9;k++){
 int j=k==8?(i+A)%(2*A):i+ds[k],z=k==8?i%A+2*A:j;
 if(X(j)<18||X(j)>W-18||Y(j)<18||Y(j)>H-18||obs[z]<0||obs[j]<0)continue;
 int d=g+(k==8?via:(k%2?14:10)+(prevp[i]>=0&&i-prevp[i]!=j-i?48:0))+hist[z];
 if(obs[z])d+=power*(k==8?14:1)*(1+min(6,attempt[obs[z]]));
 if(d>=cost[j])continue;
 int dx=abs(X(dst)-X(j)),dy=abs(Y(dst)-Y(j));cost[j]=d;prevp[j]=i;
 pq.push({d+10*max(dx,dy)+4*min(dx,dy)+(b.l!=2&&L(j)!=b.l?via:0),d,j});
 }}
 if(last<0){cerr<<"blocked "<<nm[n]<<endl;return false;}
 vector<int>p;set<int>victims;
 for(int i=last;i!=-1;i=prevp[i])p.push_back(i);
 reverse(p.begin(),p.end());
 for(int k=0;k<int(p.size());k++){
 int i=p[k],z=k&&L(i)!=L(p[k-1])?i%A+2*A:i;
 if(obs[z]>0){
 victims.insert(obs[z]);
 for(int x=-6;x<=6;x++)for(int y=-6;y<=6;y++)hist[z+x+W*y]+=max(0,7-max(abs(x),abs(y)))*3;
 }
 if(k==0||k+1==int(p.size())||p[k+1]-i!=i-p[k-1])routes[n].push_back(point(i));
 }
 auto &v=routes[n];
 for(int k=1;k<int(v.size());k++){
 auto u=v[k-1],w=v[k];bool h=u.l!=w.l;
 tracks[n].push_back({n,h?2:u.l,u.x,u.y,w.x,w.y,h?.3:.1,false});
 }
 cerr<<nm[n]<<" steps="<<p.size()<<" bends+ends="<<v.size()<<" rip";
 for(int m:victims){cerr<<" "<<nm[m];q.push_back(m);tracks[m].clear();}
 cerr<<endl;attempt[n]++;return true;
}
int main(int argc,char**argv){
 char key;int n,t;
 while(cin>>key>>n){
 if(key=='N'){cin>>nm[n]>>soft[n]>>t;if(t)q.push_back(n);continue;}
 Ob o;o.n=n;o.pad=key=='P';cin>>o.l>>o.x>>o.y>>o.u>>o.v>>o.r;
 if(o.pad){pads.push_back(o);pins[n].push_back({(o.x+o.u)/2,(o.y+o.v)/2,o.l});}
 else tracks[n].push_back(o);
 }
 if(atoi(argv[3]))reverse(q.begin(),q.end());
 for(int it=0;!q.empty()&&it<110;it++){
 n=q.front();q.pop_front();if(!route(n,atoi(argv[1]),atoi(argv[2])))return 2;
 }
 if(!q.empty())return 3;
 for(int i:changed){cout<<nm[i];for(auto p:routes[i])cout<<" "<<p.x<<","<<p.y<<","<<p.l;cout<<endl;}
}
