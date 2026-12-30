float sqr3(vec3 a) { return dot(a, a); }

float endpoint(vec3 p, vec3 a, vec3 u, float uu) {
    vec3 d = p - a;
    float t = clamp(dot(d, u) / max(uu, 1e-24), 0.0, 1.0);
    return sqr3(d - t * u);
}

float edges(vec3 a, vec3 b, vec3 c, vec3 d) {
    vec3 u = b - a, v = d - c, w = c - a, n = cross(u, v);
    float nn = sqr3(n), uu = sqr3(u), vv = sqr3(v);
    if (nn > 1e-24) {
        float s = dot(cross(w, v), n);
        float t = dot(cross(w, u), n);
        if (s >= 0.0 && s <= nn && t >= 0.0 && t <= nn) {
            // Use actual points on the finite segments. A normal from
            // almost parallel edges can lose its direction in float32.
            vec3 residual = w + (t / nn) * v - (s / nn) * u;
            return sqr3(residual);
        }
    }
    return min(min(endpoint(a, c, v, vv), endpoint(b, c, v, vv)),
               min(endpoint(c, a, u, uu), endpoint(d, a, u, uu)));
}

bool inside(vec3 p, vec3 a, vec3 b, vec3 c, vec3 n) {
    return dot(n, cross(b - a, p - a)) >= 0.0 &&
           dot(n, cross(c - b, p - b)) >= 0.0 &&
           dot(n, cross(a - c, p - c)) >= 0.0;
}

// Vertex to face interior or edge piercing. Edges handle boundary minima.
float face(vec3 p, vec3 q, vec3 a, vec3 b, vec3 c, vec3 n) {
    float nn = sqr3(n);
    if (nn < 1e-24) return 1e20;
    float h = dot(p - a, n), k = dot(q - a, n);
    if (h * k < 0.0 && inside(p + (q - p) * (h / (h - k)), a, b, c, n))
        return 0.0;
    return inside(p, a, b, c, n) ? h * h / nn : 1e20;
}

void main() {
    uvec4 job = jobs[first + int(gl_WorkGroupID.x)];
    uvec4 row = rows[job.x];
    for (uint j = job.y + gl_LocalInvocationID.x; j < job.z; j += 128u) {
        uint ia = (row.x + j / row.w) * 3u, ib = (row.z + j % row.w) * 3u;
        vec3 a = points[ia].xyz, b = points[ia+1u].xyz, c = points[ia+2u].xyz;
        vec3 d = points[ib].xyz, e = points[ib+1u].xyz, f = points[ib+2u].xyz;
        vec3 gap = max(min(a, min(b, c)) - max(d, max(e, f)),
                       min(d, min(e, f)) - max(a, max(b, c)));
        if (sqr3(max(gap, vec3(0.0))) > 256.05) continue;
        vec3 n = cross(b-a, c-a), m = cross(e-d, f-d);
        float best = min(face(a,b,d,e,f,m), face(b,c,d,e,f,m));
        best = min(best, face(c,a,d,e,f,m));
        best = min(best, face(d,e,a,b,c,n));
        best = min(best, face(e,f,a,b,c,n));
        best = min(best, face(f,d,a,b,c,n));
        vec3 p[3] = vec3[3](a,b,c);
        vec3 q[3] = vec3[3](d,e,f);
        for (int u = 0; u < 3; ++u)
            for (int v = 0; v < 3; ++v)
                best = min(best, edges(p[u], p[(u+1)%3], q[v], q[(v+1)%3]));
        atomicMin(metric[job.x], floatBitsToUint(best));
    }
}
