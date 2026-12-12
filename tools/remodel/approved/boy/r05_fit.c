#include <math.h>
void rasterize(const double* uv, const double* d,const int* t,int n,int h,int w,float *z,int *face,float *bar,unsigned char *mask) {
 for(int j=0;j<n;j++){
  int a=t[3*j],b=t[3*j+1],c=t[3*j+2];
  double ax=uv[2*a],ay=uv[2*a+1],bx=uv[2*b],by=uv[2*b+1],cx=uv[2*c],cy=uv[2*c+1];
  double det=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);
  if(fabs(det)<1e-12)continue;
  int x0=fmax(0,floor(fmin(ax,fmin(bx,cx)))),x1=fmin(w,ceil(fmax(ax,fmax(bx,cx))));
  int y0=fmax(0,floor(fmin(ay,fmin(by,cy)))),y1=fmin(h,ceil(fmax(ay,fmax(by,cy))));
  for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){
   double X=x+.5-cx,Y=y+.5-cy;
   double u=((by-cy)*X+(cx-bx)*Y)/det, v=((cy-ay)*X+(ax-cx)*Y)/det,w0=1-u-v;
   if(u< -1e-6||v< -1e-6||w0< -1e-6)continue;
   int i=y*w+x;
   if(mask){mask[i]=255;continue;}
   double zz=u*d[a]+v*d[b]+w0*d[c];
   if(zz<z[i]){
    z[i]=zz;face[i]=j;bar[i*3]=u;bar[i*3+1]=v;bar[i*3+2]=w0;
   }
  }
 }
}
