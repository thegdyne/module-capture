// Plays a sound through Wash, fully wet, with its controls given as the voltages the module had.
//   play in.f32 out.f32 size=2.5 regen=1.5 style=0 hold=1@2     hold goes on 2 seconds in
// in is one channel and out is two, 48 kHz, as plain 32 bit floats. Built by score.py.
#include "sound/Wash.h"
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <vector>

using rumination::Wash;

static void put (Wash::Settings& s, const std::string& name, double v)
{
    if (name == "size") s.size = v / 5;
    else if (name == "dense") s.dense = v / 5;
    else if (name == "regen") s.regen = v / 5;
    else if (name == "speed") s.speed = v / 5;
    else if (name == "tone") s.tone = (v - 2.5) / 2.5;
    else if (name == "index") s.index = (v - 2.5) / 2.5;
    else if (name == "style") s.style = static_cast<int> (v);
    else if (name == "change") s.change = static_cast<int> (v);
    else if (name == "hold") s.hold = v > 0.5;
    else std::exit (2);
}

int main (int count, char** words)
{
    if (count < 3)
        return 2;
    std::vector<float> in;
    auto* f = std::fopen (words[1], "rb");
    if (f == nullptr)
        return 1;
    float some[4096];
    for (std::size_t n; (n = std::fread (some, 4, 4096, f)) > 0;)
        in.insert (in.end(), some, some + n);
    std::fclose (f);

    struct Change { double at; std::string name; double value; };
    std::vector<Change> later;
    Wash::Settings s;
    s.mix = 1.0;
    s.change = Wash::jump;
    for (int i = 3; i < count; ++i)
    {
        const std::string word = words[i];
        const auto equals = word.find ('='), at = word.find ('@');
        if (equals == std::string::npos)
            return 2;
        const auto name = word.substr (0, equals);
        const auto value = std::atof (word.c_str() + equals + 1);
        if (at == std::string::npos)
            put (s, name, value);
        else
            later.push_back ({ std::atof (word.c_str() + at + 1), name, value });
    }

    auto wash = std::make_unique<Wash>();
    wash->set (s);
    wash->prepare (48000.0, rumination::Random { 3 });
    std::vector<float> out;
    out.reserve (2 * in.size());
    std::size_t next = 0;
    for (std::size_t i = 0; i < in.size(); ++i)
    {
        for (; next < later.size() && static_cast<double> (i) >= later[next].at * 48000.0; ++next)
        {
            put (s, later[next].name, later[next].value);
            wash->set (s);
        }
        const auto v = wash->tick ({ in[i], in[i] });
        out.push_back (v.left);
        out.push_back (v.right);
    }
    f = std::fopen (words[2], "wb");
    if (f == nullptr)
        return 1;
    std::fwrite (out.data(), 4, out.size(), f);
    std::fclose (f);
}
