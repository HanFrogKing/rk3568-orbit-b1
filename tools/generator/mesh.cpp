#include <bits/stdc++.h>
using namespace std;
// ORBIT B1: 50 micron grid, XY origin RK3568 A1, four signal layers.
const int W=1121,H=1081,O=560,P=360,N=W*H,K=N*4,INF=1e9;
int d[]={1,W+1,W,W-1,-1,-W-1,-W,-W+1};int t[K],v[N],st[K],par[K],g[K],vn[N],hint[K],loss[K],pad[N],tg[K];signed char dir[K];int gen=0;
int pos(double x,double y,int z=0){return N*z+(lround(20*y)+P)*W+O+lround(x*20);}
void mark(int &r,int s){r=r==0||r==s?s:-1;}
void obs(int typ,int id,int l,double x,double y,double X,double Y,double r,double margin=0){
 // typ 0 segment / 1 round pad / 2 rect pad / 3 via / 4 NPTH
 double R=r+.6,dx=X-x,dy=Y-y,den=dx*dx+dy*dy;
 for(int j=max(0,(int)floor(P+20*(min(y,Y)-R)));j<=min(H-1,(int)ceil(P+20*(max(y,Y)+R)));++j)
 for(int i=max(0,(int)floor(O+20*(min(x,X)-R)));i<=min(W-1,(int)ceil(O+20*(max(x,X)+R)));++i){int a=i+j*W;double u=(i-O)*.05-x,w=(j-P)*.05-y;
 if(typ==2){u=max({0.,-u,u-dx});w=max({0.,-w,w-dy});}else if(den>0){double z=clamp((u*dx+w*dy)/den,0.,1.);u-=z*dx;w-=z*dy;}double dist=sqrt(u*u+w*w)-r;
 if(dist<.227)mark(v[a],id);if(typ==3&&dist<.161)vn[a]=-1;
 if((typ==1||typ==2)&&dist<.178)pad[a]=1;
 if(typ==3&&abs(u)<1e-6&&abs(w)<1e-6)vn[a]=id;
 for(int b=typ>=3?a:a+N*l;b<K;b+=N){if(dist<.147)mark(t[b],id);else if(dist<.147+margin)mark(hint[b],id);else if(dist<.186+margin)loss[b]=max(loss[b],3);if(typ<3)break;}
 }}
struct Node{int f,g,a;bool operator<(const Node&b)const{return f!=b.f?f>b.f:g<b.g;}};
int oct(int x,int y){x=abs(x);y=abs(y);return max(x,y)*10+min(x,y)*4;}
int id; bool same(int a){return a==0||a==id;}
int countvisit=0;
vector<int> search(int s,int e,int mode,int barrel,int turn,int strict,int direct,double mul){
 int tx=e%W,ty=(e%N)/W,tl=e/N;gen++;priority_queue<Node> pq;int best=INF,term=-1;countvisit=0;
 auto put=[&](int a,int pr,int cost,int m){int b=a%N;int h=mode?0:oct(tx-b%W,ty-b/W)+(a/N==tl?0:barrel);int score=cost+int(mul*h);if(score>=best)return;st[a]=gen;par[a]=pr;dir[a]=m;g[a]=cost;pq.push({score,cost,a});};
 if(!same(t[s])||(!mode&&!same(t[e])))return {};put(s,-1,0,-1);
 while(!pq.empty()){
 auto [f,c,a]=pq.top();pq.pop();if(f>=best)break;if(c!=g[a])continue;if(++countvisit>1100000)break;
 if(!mode&&a==e){term=a;break;}int b=a%N,ex=dir[a];
 if(same(v[b])&&(vn[b]==0||vn[b]==id)){
 int vc=vn[b]==id?0:((pad[b]&&!direct)?(mode?205:155):0);if(mode){if(c+vc<best){best=c+vc;term=a;}}else{
 for(int j=b;j<K;j+=N){if(a==j||!same(t[j])||ex==-2)continue;int cost=c+barrel+vc;
 if(st[j]!=gen||g[j]>cost)put(j,a,cost,-2);}}}
 for(int m=0;m<8;m++){int j=a+d[m];int diff=ex<0?0:min(abs(ex-m),8-abs(ex-m));if(diff>2||!same(t[j]))continue;int cost=c+10+4*(m%2)+turn*diff*diff;if(st[j]==gen&&g[j]<=cost)continue;
 if(!same(hint[j])){if(strict)continue;cost+=12;}cost+=loss[j];if(st[j]!=gen||g[j]>cost)put(j,a,cost,m);}
 }
 vector<int> path;if(term<0)return path;for(int a=term;a!=-1;a=par[a])path.push_back(a);reverse(path.begin(),path.end());if(mode)path.push_back(term>=N?term%N:term+N);return path;
}
double X(int a){return (a%W-O)*.05;}double Y(int a){return ((a%N)/W-P)*.05;}
int main(){ios::sync_with_stdio(false);cin.tie(nullptr);string mark1;int m,l,L,z,bar,turn,prio,dr;double x,y,u,w,r,mg;string label;
 for(int j=0;j<H;j++)for(int i=0;i<W;i++)if(i<11||j<11||i>W-12||j>H-12||min(i,W-1-i)+min(j,H-1-j)<48)for(int a=i+j*W;a<K;a+=N)t[a]=-1;
 while(cin>>mark1){if(mark1=="O"){cin>>m>>id>>l>>x>>y>>u>>w>>r>>mg;obs(m,id,l,x,y,u,w,r,mg);continue;}
 cin>>label>>id>>l>>x>>y>>L>>u>>w>>z>>bar>>turn>>mg>>dr>>prio;int s=pos(x,y,l),e=pos(u,w,L);vector<int>path;
 for(int pass=0;pass<4;pass++){if(z&&pass%2==1)continue;bool rev=pass%2;path=search(rev?e:s,rev?s:e,z,bar,turn,pass<2,dr,1.21);if(!path.empty()){if(rev)reverse(path.begin(),path.end());break;}}
 if(path.empty()){cerr<<"FAIL "<<label<<" "<<id<<" blocks "<<t[s]<<" "<<t[e]<<" visited "<<countvisit<<endl;continue;}
 vector<int>p;for(int i=0;i<path.size();i++)if(i==0||i+1==path.size()||path[i]-path[i-1]!=path[i+1]-path[i])p.push_back(path[i]);
 cout<<label;int a=-1;for(int b:p){cout<<" "<<b/N<<","<<b%W-O<<","<<(b%N)/W-P;if(a!=-1){if(a/N!=b/N){if(vn[b%N]!=id)obs(3,id,0,X(b),Y(b),X(b),Y(b),.125,.025);}
 else obs(0,id,a/N,X(a),Y(a),X(b),Y(b),.045,mg);}a=b;}cout<<"\n";
 }
}
