#include "sound/ComplexOscillator.h"
#include <cstdio>
#include <cstdlib>
// lines in: way master morph fold mod damp seconds pre third ; floats out
using namespace rumination;
int main (int argc, char** argv)
{
    const double rate = std::atof (argv[1]); int w, m; double x[6];
    while (std::scanf ("%d %d %lf %lf %lf %lf %lf %lf", &w, &m, x, x + 1, x + 2, x + 3, x + 4, x + 5) == 8)
    {
        ComplexOscillator o;
        o.set ({ .hzA = 111.24f, .hzB = 177.725f, .morph = (float) x[0], .fold = (float) x[1], .mod = (float) x[2], .damp = (float) x[3], .way = (ComplexOscillator::Way) w, .master = (ComplexOscillator::Master) m });
        o.prepare (rate);
        for (int i = 0; i < (int) (x[5] * rate); ++i) o.tick();   // so the third is somewhere else
        o.restart();
        for (int i = 0; i < (int) (x[4] * rate); ++i) { float v = o.tick(); std::fwrite (&v, 4, 1, stdout); }
    }
}
