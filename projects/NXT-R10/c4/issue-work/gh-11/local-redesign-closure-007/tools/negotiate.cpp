#include<bits/stdc++.h>
using namespace std;
// A grid node represents a trace centre on F/B or the centre of a plated via.
int X,Y,N; double h,W,H;
struct Pad {int id,l; double x,y,a,b,r,g;vector<int> pts;};
struct Class {double r,g;vector<short> fixed,occ;};
vector<Class> cs;
struct Net {string name;int c;vector<Pad> pads;vector<vector<int>> paths;int misses=0;};
vector<Net> nets(1);map<string,int> ids;
int id(string s){if(!ids.count(s)){ids[s]=nets.size();nets.push_back({s});}return ids.at(s);}
vector<int> order;vector<Pad> obs;
vector<float> hist,distx;
vector<int> prevx,tag,tree,seen,viaBan;
int tick=1,tt=1;
int x(int p){return p%X;} int y(int p){return p%N/X;}
double D(int a,int b){int dx=abs(x(a)-x(b)),dy=abs(y(a)-y(b));return max(dx,dy)+0.41421356*min(dx,dy);}
int cls(double r,double g){
 for(int i=0;i<cs.size();i++)if(cs[i].r==r&&cs[i].g==g)return i;
 cs.push_back({r,g,vector<short>(3*N),vector<short>(3*N)});return cs.size()-1;
}
void mark(short& v,int n){v=(!v||v==n)?n:-1;}
void init(){
 hist.resize(3*N);distx.resize(2*N);prevx.resize(2*N);tag.resize(2*N);tree.resize(2*N);seen.resize(2*N);viaBan.resize(N);
 for(auto &c:cs)for(int i=0;i<N;i++){
  double e=min({x(i)*h,y(i)*h,W-x(i)*h,H-y(i)*h});
  if(e<.53+c.r)c.fixed[i]=c.fixed[N+i]=-1;
  if(e<.85)c.fixed[2*N+i]=-1;
 }
 for(auto &o:obs){
  int ix=round(o.x/h),iy=round(o.y/h),a=ceil((o.a+o.r+2.5)/h),b=ceil((o.b+o.r+2.5)/h);
  for(int j=max(0,iy-b);j<=min(Y-1,iy+b);j++)for(int i=max(0,ix-a);i<=min(X-1,ix+a);i++){
   int p=j*X+i;double dx=abs(o.x-i*h)-o.a,dy=abs(o.y-j*h)-o.b;
   double d=((dx<=0&&dy<=0)?max(dx,dy):hypot(max(dx,0.),max(dy,0.)))-o.r;
   if(d<=-.075)for(int l=0;l<2;l++)if(o.l>>l&1)o.pts.push_back(p+l*N);
   for(auto &c:cs){
    double g=max(o.g,c.g)+.012;
    if(d<g+c.r)for(int l=0;l<2;l++)if(o.l>>l&1)mark(c.fixed[p+l*N],o.id);
    if(d<g+.3)mark(c.fixed[2*N+p],d<.46?-1:o.id);
   }
  }
  if(o.id>0)nets[o.id].pads.push_back(o);
 }
}
struct Mask{vector<int> line,via;};
map<tuple<int,int,bool>,Mask> masks;
// Stamp the full keepout for each route, including corners. Delta permits exact rip-up.
void stamp(int n,int delta){
 auto &u=nets[n];
 for(int j=0;j<cs.size();j++)for(int via=0;via<2;via++){
  auto &c=cs[j];auto &m=masks[{u.c,j,via}];double r=(via?.3:cs[u.c].r)+max(c.g,cs[u.c].g)+.014;
  if(m.line.empty()){
   int z=ceil((r+.31)/h);
   for(int a=-z;a<=z;a++)for(int b=-z;b<=z;b++){
    double d=h*h*(a*a+b*b);if(d<(r+c.r)*(r+c.r))m.line.push_back(a*X+b);
    if(d<(r+.3)*(r+.3))m.via.push_back(a*X+b);
   }
  }
  auto bump=[&](int p,vector<int>&v){if(x(p)*h>3&&x(p)*h<W-3&&y(p)*h>3&&y(p)*h<H-3){for(int i:v)c.occ[p+i]+=delta;return;}for(int i:v)if(p+i>=0&&p+i<3*N&&abs(x(p+i)-x(p))<X/2&&(p+i)/N==p/N)c.occ[p+i]+=delta;};
  for(auto &branch:u.paths)for(int p:branch)if((p>=2*N)==via){
   if(via){bump(p-2*N,m.line);bump(p-N,m.line);}else bump(p,m.line);
   bump(2*N+p%N,m.via);
  }
 }
}
struct Q {float f,d;int p;bool operator<(Q b)const{return f>b.f;}};
int turns=0;
void route(int n,float price,bool strict){
 auto& u=nets[n];auto &c=cs[u.c];auto &pads=u.pads;u.paths.clear();u.misses=0;
 if(pads.size()<2)return;
 bool cath=u.name.rfind("/K",0)==0; double cx=-1,side=0; if(cath){for(auto &o:pads)if(o.l==1)cx=o.x; for(auto &o:pads)if(o.l==3)side=o.x>cx?1:-1;}
 auto legal=[&](int p){return (!c.fixed[p]||c.fixed[p]==n)&&(!strict||!c.occ[p]);};
 auto cost=[&](int p){return ((u.name=="/HV"&&y(p)*h>24&&y(p)*h<64&&x(p)*h<99)?30.f:0.f)+((cath&&p>=N&&y(p)*h<54&&(x(p)*h-cx)*side<3.25)?12.f:0.f)+hist[p]+(c.occ[p]?price:0.f);};
 ++tt;
 vector<int> active;vector<bool> done(pads.size());
 auto attach=[&](int p){if(tree[p]!=tt)tree[p]=tt,active.push_back(p);};
 auto include=[&](int i){for(int p:pads[i].pts)if(legal(p))attach(p);done[i]=true;};
 include(0);
 for(size_t k=1;k<pads.size();k++){
  int a=-1;double best=1e12;
  for(int i=0;i<pads.size();i++)if(!done[i])for(int j=0;j<pads.size();j++)if(done[j]){
   double d=hypot(pads[i].x-pads[j].x,pads[i].y-pads[j].y);if(d<best)a=i,best=d;
  }
  ++tick;
  priority_queue<Q> q;
  int xl=X,xr=-1,yl=Y,yr=-1;
  for(int p:active){xl=min(xl,x(p));xr=max(xr,x(p));yl=min(yl,y(p));yr=max(yr,y(p));}
  auto push=[&](int p,int prev,float d){
   if(tag[p]==tick&&d>=distx[p])return;
   tag[p]=tick;distx[p]=d;prevx[p]=prev;
   int dx=max({0,xl-x(p),x(p)-xr}),dy=max({0,yl-y(p),y(p)-yr});
   q.push({d+1.08f*(max(dx,dy)+.4142f*min(dx,dy)),d,p});
  };
  for(int p:pads[a].pts)if(legal(p))push(p,-1,cost(p));
  int found=-1;
  while(!q.empty()){
   auto [f,d,p]=q.top();q.pop();if(seen[p]==tick)continue;seen[p]=tick;
   if(tree[p]==tt){found=p;break;}
   for(int step:{1,-1,X,-X,X+1,X-1,1-X,-1-X}){
    int v=p+step;if(seen[v]==tick||!legal(v))continue;
    float turn=prevx[p]>=0&&abs(p-prevx[p])!=N&&p-prevx[p]!=step?1.7:0;
    push(v,p,d+turn+cost(v)+(abs(step)==1||abs(step)==X?1:1.414214));
   }
   int i=p%N,v=p<N?p+N:p-N;
   if(seen[v]!=tick&&viaBan[i]!=tt&&legal(i+2*N)&&legal(v))
    push(v,p,d+3.5/h+cost(i+2*N)*2+cost(v));
  }
  if(found<0){if(turns++<20)cerr<<u.name<<"@"<<pads[a].x<<","<<pads[a].y<<" ";u.misses++;include(a);continue;}
  vector<int> path;
  for(int p=found;p!=-1;p=prevx[p]){
   attach(p);path.push_back(p);
   if(prevx[p]>=0&&abs(p-prevx[p])==N){
    path.push_back(p%N+2*N);
    int z=ceil(.76/h);for(int i=-z;i<=z;i++)for(int j=-z;j<=z;j++)if(hypot(i,j)*h<.76&&unsigned(p%N+i+j*X)<N)viaBan[p%N+i+j*X]=tt;
   }
  }
  include(a);u.paths.push_back(path);
 }
}
void emit(ostream &out){
 for(int n:order){
 auto &u=nets[n];for(auto &v:u.paths)for(int i=0;i+1<v.size();){
 int a=v[i];if(a>=2*N){out<<u.name<<" 3 "<<x(a)*h<<" "<<y(a)*h<<" "<<x(a)*h<<" "<<y(a)*h<<" 0.6\n";i++;continue;}
 if(v[i+1]>=2*N){i++;continue;}
 int j=i+1;while(j+1<v.size()&&v[j+1]<2*N&&v[j+1]-v[j]==v[j]-v[j-1])j++;
 out<<u.name<<" "<<a/N+1<<" "<<x(a)*h<<" "<<y(a)*h<<" "<<x(v[j])*h<<" "<<y(v[j])*h<<" "<<2*cs[u.c].r<<"\n";i=j;
 }}
}
int main(int argc,char**argv){
 cin>>W>>H>>h; X=round(W/h)+1;Y=round(H/h)+1;N=X*Y;
 string name;double xx,yy,a,b,r,g,w,og;int group,l,t;
 while(cin>>name>>group>>l>>t>>xx>>yy>>a>>b>>r>>g>>w>>og){
  int n=id(name);
  if(t==4){nets[n].c=cls(w/2,og);order.push_back(n);}
  else {assert(t==0||t==3);obs.push_back({n,l,xx,yy,a,b,r,g});}
 }
 init();
 vector<int> dirty=order;mt19937 gen(7);
 for(int iter=0;iter<=(argc>1?atoi(argv[1]):65);iter++){
  bool strict=iter==(argc>1?atoi(argv[1]):65);
  if(iter)shuffle(dirty.begin(),dirty.end(),gen);
  if(strict)for(int n:dirty){stamp(n,-1);nets[n].paths.clear();}
  float price=2.0f+min(iter,50)*1.3;
  for(int n:dirty){stamp(n,-1);route(n,price,strict);stamp(n,1);}
  dirty.clear();int count=0,miss=0;
  for(int n:order){
   auto &u=nets[n];stamp(n,-1);int conflicts=0;
   for(auto &v:u.paths)for(int p:v)if(cs[u.c].occ[p]){
    conflicts++;hist[p]+=4; if(iter%10==9&&conflicts==1)cerr<<u.name<<" at "<<x(p)*h<<","<<y(p)*h<<","<<p/N<<" ";for(int j=-6;j<=6;j++)for(int i=-6;i<=6;i++)if(i*i+j*j<=36&&unsigned(p+i+j*X)<3*N)hist[p+i+j*X]+=.15f;
    for(int k:{1,-1,X,-X})hist[p+k]+=.28;
   }
   if(iter%10==9&&conflicts)cerr<<u.name<<"#"<<conflicts<<" ";if(conflicts)dirty.push_back(n);count+=conflicts;miss+=u.misses;
   if(u.misses&&(iter==0||strict||!conflicts&&iter%10==0))cerr<<u.name<<":"<<u.misses<<" ";
   stamp(n,1);
  }
  cerr<<"iter "<<iter<<" nets "<<dirty.size()<<" collisions "<<count<<" missing "<<miss<<" time "<<clock()/1e6<<endl;
  if(dirty.empty())break;
  if(iter%21==20&&!strict){for(int v:order)if(cs[nets[v].c].g<1&&find(dirty.begin(),dirty.end(),v)==dirty.end())dirty.push_back(v);}
 }
 emit(cout);
}
