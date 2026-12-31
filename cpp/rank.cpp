// Native bounded top-k TF-IDF cosine ranking. Input contains only public hashed tokens.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <queue>
#include <stdexcept>
#include <string>
#include <vector>
struct Hit { size_t row; double score; };
bool better(const Hit& a,const Hit& b) {
    return a.score>b.score || (a.score==b.score && a.row<b.row);
}
struct Better {bool operator()(const Hit&a,const Hit&b) const {return better(a,b);}};
int main() {
    size_t n,d,k;
    if(!(std::cin>>n>>d>>k)||n>5000||d==0||d>512||k==0||k>50) return 2;
    std::vector<double> q(d);
    double qnorm=0;
    for(double& v:q){ if(!(std::cin>>v)||!std::isfinite(v)||std::abs(v)>1e9)return 2;qnorm+=v*v;}
    std::priority_queue<Hit,std::vector<Hit>,Better> heap;
    for(size_t i=0;i<n;++i){
        double dot=0,norm=0,v;
        for(size_t j=0;j<d;++j){if(!(std::cin>>v)||!std::isfinite(v)||std::abs(v)>1e9)return 2;dot+=q[j]*v;norm+=v*v;}
        if(norm==0||qnorm==0)continue;
        double s=dot/std::sqrt(norm*qnorm);
        if(s<=0)continue;
        Hit h{i,s};
        if(heap.size()<k)heap.push(h);
        else if(better(h,heap.top())){heap.pop();heap.push(h);}
    }
    std::vector<Hit> out;
    while(!heap.empty()){out.push_back(heap.top());heap.pop();}
    std::sort(out.begin(),out.end(),better);
    std::cout.precision(17);
    for(auto h:out) std::cout<<h.row<<" "<<h.score<<"\n";
}
