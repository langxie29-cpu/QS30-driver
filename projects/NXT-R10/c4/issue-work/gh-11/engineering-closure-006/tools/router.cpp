#include <bits/stdc++.h>
using namespace std;
struct Obs{double x,y,a,b,r,gap;string net;int group,layers,type;};
struct Seg{double x1,y1,x2,y2,w;int layer;string net;};
struct Via{double x,y;string net;};
static double distRR(double px,double py,double cx,double cy,double a,double b,double r){
 double dx=fabs(px-cx)-a, dy=fabs(py-cy)-b;
 if(dx<=0&&dy<=0) return max(dx,dy)-r;
 double ex=max(dx,0.0), ey=max(dy,0.0);
 return sqrt(ex*ex+ey*ey)-r;
}
static double distSeg(double px,double py,double x1,double y1,double x2,double y2){
 double vx=x2-x1,vy=y2-y1,l2=vx*vx+vy*vy;
 double t=l2>0?((px-x1)*vx+(py-y1)*vy)/l2:0;
 t=max(0.0,min(1.0,t));
 double qx=x1+t*vx,qy=y1+t*vy;
 return hypot(px-qx,py-qy);
}
int main(){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 double W,H,step;if(!(cin>>W>>H>>step))return 0;
 int nx=(int)floor(W/step+1e-9)+1, ny=(int)floor(H/step+1e-9)+1, N=nx*ny;
 vector<Obs> obs; vector<Seg> outSegs; vector<Via> outVias;
 string net;int group,layers,type;double x,y,a,b,r,gap,width,ownGap;
 vector<string> order; map<string,double> netWidth,netOwnGap;
 while(cin>>net>>group>>layers>>type>>x>>y>>a>>b>>r>>gap>>width>>ownGap){
  if(type!=4) obs.push_back({x,y,a,b,r,gap,net,group,layers,type});
  if(width>0){
   if(!netWidth.count(net)) order.push_back(net);
   netWidth[net]=width; netOwnGap[net]=ownGap;
  }
 }
 for(auto&myNet:order){
  double width=netWidth[myNet], ownGap=netOwnGap[myNet];
  vector<unsigned char> blocked(2*N,0), noVia(N,0);
  double margin=0.012;
  for(auto&o:obs){
   if(o.net==myNet) continue;
   double g=max(o.gap,ownGap);
   double bx0,by0,bx1,by1;
   if(o.type==1){
    bx0=min(o.x,o.x+o.a)-o.r; bx1=max(o.x,o.x+o.a)+o.r;
    by0=min(o.y,o.y+o.b)-o.r; by1=max(o.y,o.y+o.b)+o.r;
   }else{
    bx0=o.x-o.a-o.r; bx1=o.x+o.a+o.r;
    by0=o.y-o.b-o.r; by1=o.y+o.b+o.r;
   }
   double ex=g+width/2+margin+0.32;
   int x0=max(0,(int)floor((bx0-ex)/step)), x1=min(nx-1,(int)ceil((bx1+ex)/step));
   int y0=max(0,(int)floor((by0-ex)/step)), y1=min(ny-1,(int)ceil((by1+ex)/step));
   for(int iy=y0;iy<=y1;iy++)for(int ix=x0;ix<=x1;ix++){
    double px=ix*step,py=iy*step,d;
    if(o.type==1) d=distSeg(px,py,o.x,o.y,o.x+o.a,o.y+o.b)-o.r;
    else d=distRR(px,py,o.x,o.y,o.a,o.b,o.r);
    if(d<g+width/2+margin){
     if(o.layers&1) blocked[iy*nx+ix]=1;
     if(o.layers&2) blocked[N+iy*nx+ix]=1;
    }
    if(d<g+0.3+margin) noVia[iy*nx+ix]=1;
   }
  }
  for(auto&o:obs){
   if(o.net!=myNet) continue;
   if(o.type!=0&&o.type!=2) continue;
   double bx0=o.x-o.a-o.r, bx1=o.x+o.a+o.r, by0=o.y-o.b-o.r, by1=o.y+o.b+o.r;
   double ex=0.3+0.15+0.32;
   int x0=max(0,(int)floor((bx0-ex)/step)), x1=min(nx-1,(int)ceil((bx1+ex)/step));
   int y0=max(0,(int)floor((by0-ex)/step)), y1=min(ny-1,(int)ceil((by1+ex)/step));
   for(int iy=y0;iy<=y1;iy++)for(int ix=x0;ix<=x1;ix++){
    double px=ix*step,py=iy*step;
    double d=distRR(px,py,o.x,o.y,o.a,o.b,o.r);
    if(d<0.3+0.15) noVia[iy*nx+ix]=1;
   }
  }
  for(int iy=0;iy<ny;iy++)for(int ix=0;ix<nx;ix++){
   double px=ix*step,py=iy*step;
   double edge=min({px,py,W-px,H-py});
   if(edge<0.85) noVia[iy*nx+ix]=1;
   if((myNet.rfind("/K",0)==0 && (py<38 || py>70)) || edge<0.55+width/2){
    blocked[iy*nx+ix]=blocked[N+iy*nx+ix]=1;noVia[iy*nx+ix]=1;
   }
  }
  map<int,vector<int>> islands;
  for(auto&o:obs){
   if(o.net!=myNet) continue;
   double bx0,by0,bx1,by1;
   if(o.type==1){
    bx0=min(o.x,o.x+o.a)-o.r; bx1=max(o.x,o.x+o.a)+o.r;
    by0=min(o.y,o.y+o.b)-o.r; by1=max(o.y,o.y+o.b)+o.r;
   }else{
    bx0=o.x-o.a-o.r; bx1=o.x+o.a+o.r;
    by0=o.y-o.b-o.r; by1=o.y+o.b+o.r;
   }
   double ex=0.08+0.32;
   int x0=max(0,(int)floor((bx0-ex)/step)), x1=min(nx-1,(int)ceil((bx1+ex)/step));
   int y0=max(0,(int)floor((by0-ex)/step)), y1=min(ny-1,(int)ceil((by1+ex)/step));
   for(int iy=y0;iy<=y1;iy++)for(int ix=x0;ix<=x1;ix++){
    double px=ix*step,py=iy*step,d;
    if(o.type==1) d=distSeg(px,py,o.x,o.y,o.x+o.a,o.y+o.b);
    else d=distRR(px,py,o.x,o.y,o.a,o.b,o.r);
    if(d<=(o.type==1?0.065:-0.08)){
     if((o.layers&1)&&!blocked[iy*nx+ix]) islands[o.group].push_back(iy*nx+ix);
     if((o.layers&2)&&!blocked[N+iy*nx+ix]) islands[o.group].push_back(N+iy*nx+ix);
    }
   }
  }
  vector<int> gs;for(auto&kv:islands)if(!kv.second.empty())gs.push_back(kv.first);
  if(gs.size()<2) continue;
  struct Pair{double d;int a,b;};
  vector<Pair> pairs;
  for(size_t i=0;i<gs.size();i++)for(size_t j=i+1;j<gs.size();j++){
   double best=1e18;
   for(int c1:islands[gs[i]])for(int c2:islands[gs[j]]){
    int l1=c1/N,x1=c1%N%nx,y1=c1%N/nx,l2=c2/N,x2=c2%N%nx,y2=c2%N/nx;
    double d=hypot((x1-x2)*step,(y1-y2)*step)+(l1!=l2?4:0);
    best=min(best,d);
   }
   pairs.push_back({best,gs[i],gs[j]});
  }
  sort(pairs.begin(),pairs.end(),[](auto&p,auto&q){return p.d<q.d;});
  vector<int> parent(gs.size());iota(parent.begin(),parent.end(),0);
  function<int(int)> find=[&](int v){return parent[v]==v?v:parent[v]=find(parent[v]);};
  map<int,int> gidx;for(size_t i=0;i<gs.size();i++)gidx[gs[i]]=i;
  if(gs.size()>2){
   vector<int> comp(2*N,-1);
   int cid=0;
   for(int s=0;s<2*N;s++){
    if(blocked[s]||comp[s]!=-1)continue;
    queue<int> q;q.push(s);comp[s]=cid;
    while(!q.empty()){
     int u=q.front();q.pop();
     int l=u/N,idx=u%N,ux=idx%nx,uy=idx/nx;
     for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
      if(!dx&&!dy)continue;
      int vx=ux+dx,vy=uy+dy;
      if(vx<0||vy<0||vx>=nx||vy>=ny)continue;
      int v=l*N+vy*nx+vx;
      if(blocked[v]||comp[v]!=-1)continue;
      comp[v]=cid;q.push(v);
     }
     if(!noVia[idx]){
      int v=(1-l)*N+idx;
      if(!blocked[v]&&comp[v]==-1){comp[v]=cid;q.push(v);}
     }
    }
    cid++;
   }
   vector<unsigned char> gcomp(cid,0);
   vector<Pair> kept;
   for(auto&pr:pairs){
    fill(gcomp.begin(),gcomp.end(),0);
    for(int c:islands[pr.a])if(comp[c]>=0)gcomp[comp[c]]=1;
    bool ok=false;
    for(int c:islands[pr.b])if(comp[c]>=0&&gcomp[comp[c]]){ok=true;break;}
    if(ok)kept.push_back(pr);
   }
   pairs.swap(kept);
  }

  int fails=0;
  for(auto&pr:pairs){
   if(fails>=25)break;
   int ia=find(gidx[pr.a]),ib=find(gidx[pr.b]);
   if(ia==ib)continue;
   vector<int> src=islands[gs[ia]],dst=islands[gs[ib]];
   vector<double> dist(2*N,1e18);vector<int> prev(2*N,-1);
   priority_queue<pair<double,int>,vector<pair<double,int>>,greater<>> pq;
   for(int c:src){dist[c]=0;pq.push({0,c});}
   vector<unsigned char> isDst(2*N,0);for(int c:dst)isDst[c]=1;
   int found=-1,expanded=0;
   while(!pq.empty()&&expanded<1150000){
    auto[du,u]=pq.top();pq.pop();if(du>dist[u]+1e-9)continue;
    if(isDst[u]){found=u;break;}
    expanded++;
    int l=u/N,idx=u%N,ux=idx%nx,uy=idx/nx;
    for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
     if(!dx&&!dy)continue;
     int vx=ux+dx,vy=uy+dy;if(vx<0||vy<0||vx>=nx||vy>=ny)continue;
     int vi=vy*nx+vx,v=l*N+vi;if(blocked[v])continue;
     double nd=du+hypot(dx,dy)*step;
     if(prev[u]>=0 && prev[u]/N==l && u-prev[u]!=v-u) nd+=0.22;
     if(nd<dist[v]){dist[v]=nd;prev[v]=u;pq.push({nd,v});}
    }
    if(!noVia[idx]){
     int v=(1-l)*N+idx;
     if(!blocked[v]&&du+4<dist[v]){dist[v]=du+4;prev[v]=u;pq.push({du+4,v});}
    }
   }
   if(found<0){fails++;continue;}
   vector<int> path;for(int u=found;u!=-1;u=prev[u])path.push_back(u);
   reverse(path.begin(),path.end());
   for(int c:path)islands[gs[ia]].push_back(c);
   for(int c:islands[gs[ib]])islands[gs[ia]].push_back(c);
   parent[ib]=ia;
   vector<Seg> newSegs; vector<Via> newVias;
   for(size_t k=0;k+1<path.size();k++){
    int u=path[k],v=path[k+1];
    int lu=u/N,lv=v/N,iu=u%N,iv=v%N;
    if(lu!=lv){newVias.push_back({(iu%nx)*step,(iu/nx)*step,myNet});for(int j=max(0,iu/nx-10); j<=min(ny-1,iu/nx+10); j++)
      for(int i=max(0,iu%nx-10);i<=min(nx-1,iu%nx+10);i++)
        if(hypot(i-iu%nx,j-iu/nx)*step<0.76) noVia[j*nx+i]=1;
    continue;}
    int ux=iu%nx,uy=iu/nx,vx=iv%nx,vy=iv/nx;
    newSegs.push_back({ux*step,uy*step,vx*step,vy*step,width,lu+1,myNet});
   }
   vector<Seg> merged;
   for(auto&s:newSegs){
    if(!merged.empty()){
     auto&p=merged.back();
     if(p.layer==s.layer&&fabs(p.x2-s.x1)<1e-9&&fabs(p.y2-s.y1)<1e-9){
      double dx1=p.x2-p.x1,dy1=p.y2-p.y1,dx2=s.x2-s.x1,dy2=s.y2-s.y1;
      double cr=dx1*dy2-dy1*dx2;
      if(fabs(cr)<1e-9){p.x2=s.x2;p.y2=s.y2;continue;}
     }
    }
    merged.push_back(s);
   }
   for(auto&s:merged){
    outSegs.push_back(s);
    obs.push_back({s.x1,s.y1,s.x2-s.x1,s.y2-s.y1,s.w/2,ownGap,myNet,0,1<<(s.layer-1),1});
   }
   for(auto&v:newVias){
    outVias.push_back(v);
    obs.push_back({v.x,v.y,0,0,0.3,ownGap,myNet,0,3,2});
   }
  }
 }
 for(auto&s:outSegs)cout<<s.net<<" "<<s.layer<<" "<<s.x1<<" "<<s.y1<<" "<<s.x2<<" "<<s.y2<<" "<<s.w<<"\n";
 for(auto&v:outVias)cout<<v.net<<" 3 "<<v.x<<" "<<v.y<<" "<<v.x<<" "<<v.y<<" 0.6\n";
 return 0;
}
