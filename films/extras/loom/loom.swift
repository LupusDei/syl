// The loom: joins finished scenes into one film without sound.
// The spider in the scene throws a thread, a web opens the next scene, a ribbon of light turns thread into a living picture, and years hang on a line.
//   loom cut.json out.mp4 [first frame] [last frame]        or        loom cut.json picture.png frame
import AppKit
import Accelerate

// ---------------------------------------------------------------- the plan
struct Inset: Decodable { let file: String; let start, x, y, w, h, lean, near, from, to, back, end: Double }
struct Paint: Decodable {
    let at, seconds: Double; let way: Int; let x, y: Double?
    /// The point out of which the light bursts, if it does not travel along a way.
    var source: CGPoint? { x.flatMap { a in y.map { CGPoint(x: a, y: $0) } } }
}
struct Enter: Decodable { let kind: String; let seconds, x, y: Double; let gold: Bool; let fromX, fromY: Double? }
struct Shot: Decodable { let file: String; let thread: String?; let start, last, at, until: Double; let pace: Int?; let paint: Paint?; let enter: Enter?; let inset: Inset? }
struct Label: Decodable { let text: String; let from, to, x, y, height: Double; let gold, line: Bool }
struct Film: Decodable { let fps: Double; let width, height: Int; let seconds, opening, closing: Double; let shots: [Shot]; let labels: [Label]; let ffmpeg: String }

/// The plan of the film; the program (main.swift) reads it before anything is drawn.
var film: Film!
func read(_ path: String) -> Film { try! JSONDecoder().decode(Film.self, from: Data(contentsOf: URL(fileURLWithPath: path))) }
/// Everything is drawn as if the picture were 720 x 960; K turns that into real pixels.
let W = film.width, H = film.height, WD = 720.0, HD = 960.0, K = Double(film.width) / 720, PIXELS = film.width * film.height

func clamp(_ x: Double, _ lo: Double = 0, _ hi: Double = 1) -> Double { min(hi, max(lo, x)) }
func ease(_ x: Double) -> Double { let t = clamp(x); return t * t * (3 - 2 * t) }
/// 0 before a, 1 after b, a straight line between them.
func ramp(_ t: Double, _ a: Double, _ b: Double) -> Double { b > a ? clamp((t - a) / (b - a)) : (t >= a ? 1 : 0) }
/// The same "random" numbers in every run and in every process.
func chance(_ n: Int, _ salt: Int = 0) -> Double { let s = sin(Double(n) * 12.9898 + Double(salt) * 78.233) * 43758.5453; return s - s.rounded(.down) }

// ---------------------------------------------------------------- pictures
/// One frame in memory, with a drawing context whose point (0,0) is the top left corner.
final class Picture {
    let data: UnsafeMutablePointer<UInt8>, ctx: CGContext
    init() {
        data = .allocate(capacity: PIXELS * 4); data.initialize(repeating: 0, count: PIXELS * 4)
        ctx = CGContext(data: data, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                        bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
        ctx.translateBy(x: 0, y: Double(H)); ctx.scaleBy(x: K, y: -Double(H) / HD); ctx.interpolationQuality = .high; ctx.setLineCap(.round); ctx.setLineJoin(.round)
    }
    deinit { data.deallocate() }
    func copy(from other: Picture) { memcpy(data, other.data, PIXELS * 4) }
}
extension CGContext {
    /// Images are stored bottom up; turn them so that they stand upright in our top-down drawing.
    func put(_ image: CGImage, _ r: CGRect) { saveGState(); translateBy(x: r.minX, y: r.maxY); scaleBy(x: 1, y: -1); draw(image, in: CGRect(x: 0, y: 0, width: r.width, height: r.height)); restoreGState() }
}
/// A grey picture that says how much of the new scene shows (0 to 255).
final class Mask {
    let w: Int, h: Int, data: UnsafeMutablePointer<UInt8>, ctx: CGContext
    init(_ width: Int, _ height: Int) {
        w = width; h = height; data = .allocate(capacity: w * h)
        ctx = CGContext(data: data, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue)!
        ctx.translateBy(x: 0, y: Double(h)); ctx.scaleBy(x: Double(w) / WD, y: -Double(h) / HD); ctx.setLineCap(.round); ctx.setLineJoin(.round); ctx.interpolationQuality = .high
    }
    func fill(_ grey: Double) { ctx.setFillColor(gray: grey, alpha: 1); ctx.fill(CGRect(x: 0, y: 0, width: WD, height: HD)) }
    func soften(_ size: Int) {
        let spare = UnsafeMutablePointer<UInt8>.allocate(capacity: w * h); defer { spare.deallocate() }
        for _ in 0..<2 {
            var a = vImage_Buffer(data: data, height: UInt(h), width: UInt(w), rowBytes: w), b = vImage_Buffer(data: spare, height: UInt(h), width: UInt(w), rowBytes: w)
            vImageBoxConvolve_Planar8(&a, &b, nil, 0, 0, UInt32(size), UInt32(size), 0, vImage_Flags(kvImageEdgeExtend))
            vImageBoxConvolve_Planar8(&b, &a, nil, 0, 0, UInt32(size), UInt32(size), 0, vImage_Flags(kvImageEdgeExtend))
        }
    }
}
/// a where the mask is black, b where it is white, and a glow (blue, green, red) along the border between them.
func mix(_ a: Picture, _ b: Picture, _ mask: UnsafePointer<UInt8>, _ glow: (Int, Int, Int), into out: Picture) {
    let p = a.data, q = b.data, o = out.data
    for i in 0..<PIXELS {
        let m = Int(mask[i]), n = 255 - m, g = m * n, k = i * 4
        o[k] = UInt8(min(255, (Int(p[k]) * n + Int(q[k]) * m) / 255 + g * glow.0 / 16256))
        o[k + 1] = UInt8(min(255, (Int(p[k + 1]) * n + Int(q[k + 1]) * m) / 255 + g * glow.1 / 16256))
        o[k + 2] = UInt8(min(255, (Int(p[k + 2]) * n + Int(q[k + 2]) * m) / 255 + g * glow.2 / 16256))
        o[k + 3] = 255
    }
}

// ---------------------------------------------------------------- reading clips
/// Reads one clip frame by frame; after its end the last frame stays.
final class Clip {
    let process = Process(), pipe = Pipe(), name: String, w: Int, h: Int, data: UnsafeMutablePointer<UInt8>; var pictures = 0
    init(_ file: String, _ start: Double, _ width: Int = W, _ height: Int = H) {
        name = file; w = width; h = height; data = .allocate(capacity: w * h * 4); data.initialize(repeating: 0, count: w * h * 4)
        process.executableURL = URL(fileURLWithPath: film.ffmpeg)
        process.arguments = ["-v", "error", "-ss", String(format: "%.4f", max(0, start - 0.0008)), "-i", file, "-an", "-vf", "fps=\(Int(film.fps)),scale=\(w):\(h):in_color_matrix=bt709:flags=bicubic", "-f", "rawvideo", "-pix_fmt", "bgra", "-"]
        process.standardOutput = pipe; process.standardInput = FileHandle.nullDevice; process.standardError = FileHandle.nullDevice; try! process.run()
    }
    func next() {
        let fd = pipe.fileHandleForReading.fileDescriptor, size = w * h * 4
        let fresh = UnsafeMutablePointer<UInt8>.allocate(capacity: size); defer { fresh.deallocate() }
        if fill(fresh, size, fd) { memcpy(data, fresh, size); pictures += 1 } else if pictures == 0 { fatalError("no picture in \(name), error \(errno)") }
    }
    /// Reads until one whole picture is there; false at the end of the clip.
    func fill(_ into: UnsafeMutablePointer<UInt8>, _ size: Int, _ fd: Int32) -> Bool {
        var got = 0
        while got < size {
            let n = Darwin.read(fd, into + got, size - got)
            if n > 0 { got += n } else if n == 0 || errno != EINTR { return false }
        }
        return true
    }
    func image() -> CGImage {
        CGImage(width: w, height: h, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue),
                provider: CGDataProvider(data: Data(bytes: data, count: w * h * 4) as CFData)!, decode: nil, shouldInterpolate: true, intent: .defaultIntent)!
    }
    deinit { process.terminate(); data.deallocate() }
}

// ---------------------------------------------------------------- lines and threads
typealias Point = CGPoint
func point(_ x: Double, _ y: Double) -> Point { Point(x: x, y: y) }
func between(_ a: Point, _ b: Point, _ t: Double) -> Point { point(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t) }
func distance(_ a: Point, _ b: Point) -> Double { hypot(b.x - a.x, b.y - a.y) }
/// A line of many points that knows how long it is.
struct Line {
    let points: [Point], lengths: [Double]
    init(_ p: [Point]) { points = p; var l = [0.0]; for i in 1..<max(1, p.count) { l.append(l[i - 1] + distance(p[i - 1], p[i])) }; lengths = l }
    var length: Double { lengths.last! }
    func at(_ s: Double) -> Point {
        let s = clamp(s, 0, length); var lo = 0, hi = lengths.count - 1
        while hi - lo > 1 { let m = (lo + hi) / 2; if lengths[m] <= s { lo = m } else { hi = m } }
        return hi == 0 || lengths[hi] == lengths[lo] ? points[lo] : between(points[lo], points[hi], (s - lengths[lo]) / (lengths[hi] - lengths[lo]))
    }
    /// The direction across the line, one point long.
    func across(_ s: Double) -> Point { let a = at(s - 2), b = at(s + 2), d = max(1e-6, distance(a, b)); return point(-(b.y - a.y) / d, (b.x - a.x) / d) }
    /// Points from a to b along the line, a few points apart, moved sideways by `off`.
    func piece(_ a: Double, _ b: Double, _ step: Double = 4, _ off: (Double) -> Double = { _ in 0 }) -> [Point] {
        guard b > a else { return [] }
        let n = max(1, Int(((b - a) / step).rounded(.up)))
        return (0...n).map { i in let s = a + (b - a) * Double(i) / Double(n), p = at(s), c = across(s), o = off(s); return point(p.x + c.x * o, p.y + c.y * o) }
    }
}
/// A smooth curve through all given points.
func curve(_ p: [Point]) -> Line {
    var out: [Point] = []
    for i in 0..<(p.count - 1) {
        let a = p[max(0, i - 1)], b = p[i], c = p[i + 1], d = p[min(p.count - 1, i + 2)]
        for k in 0..<24 {
            let t = Double(k) / 24, u = t * t, v = u * t
            func f(_ a: Double, _ b: Double, _ c: Double, _ d: Double) -> Double { 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * u + (3 * b - a - 3 * c + d) * v) }
            out.append(point(f(a.x, b.x, c.x, d.x), f(a.y, b.y, c.y, d.y)))
        }
    }
    return Line(out + [p.last!])
}
/// The same line without sharp bends: every point becomes the middle of its neighbourhood.
func rounded(_ line: Line, _ reach: Double) -> Line {
    let step = 6.0, n = Int(line.length / step), wide = Int(reach / step); var p = (0...n).map { line.at(Double($0) * step) }
    for _ in 0..<2 {
        p = p.indices.map { i in
            let near = p[max(0, i - min(wide, i, n - i))...min(n, i + min(wide, i, n - i))], k = Double(near.count)
            return point(near.reduce(0) { $0 + $1.x } / k, near.reduce(0) { $0 + $1.y } / k)
        }
    }
    return Line(p)
}
struct Shade { let core: NSColor, soft: NSColor, glow: NSColor }
let SILVER = Shade(core: NSColor(red: 0.97, green: 0.99, blue: 1, alpha: 1), soft: NSColor(red: 0.60, green: 0.74, blue: 1, alpha: 1), glow: NSColor(red: 0.45, green: 0.66, blue: 1, alpha: 1))
let GOLD = Shade(core: NSColor(red: 1, green: 0.95, blue: 0.76, alpha: 1), soft: NSColor(red: 1, green: 0.74, blue: 0.27, alpha: 1), glow: NSColor(red: 1, green: 0.60, blue: 0.12, alpha: 1))
extension CGContext {
    func stroke(_ lines: [[Point]], _ width: Double, _ colour: NSColor, _ alpha: Double = 1, glow: NSColor? = nil, blur: Double = 0) {
        saveGState(); setLineWidth(width); setStrokeColor(colour.withAlphaComponent(alpha).cgColor)
        if let g = glow { setShadow(offset: .zero, blur: blur * K, color: g.withAlphaComponent(alpha).cgColor) }
        for l in lines where l.count > 1 { beginPath(); addLines(between: l); strokePath() }
        restoreGState()
    }
    func strokeAll(_ lines: [[Point]], _ width: Double, _ colour: NSColor, _ alpha: Double, glow: NSColor, blur: Double) {
        saveGState(); setLineWidth(width); setStrokeColor(colour.withAlphaComponent(alpha).cgColor); setShadow(offset: .zero, blur: blur * K, color: glow.withAlphaComponent(alpha).cgColor)
        beginPath(); for l in lines where l.count > 1 { move(to: l[0]); for p in l.dropFirst() { addLine(to: p) } }; strokePath(); restoreGState()
    }
}

// ---------------------------------------------------------------- numbers made of thread
/// Every digit as one or two strokes in a box 0.62 wide and 1 high (y points up): "M x y", "L x y", "C x y x y x y".
let STROKES: [Character: [String]] = [
    "0": ["M .31 1 C .06 1 0 .74 0 .5 C 0 .26 .06 0 .31 0 C .56 0 .62 .26 .62 .5 C .62 .74 .56 1 .31 1"],
    "1": ["M .08 .78 L .33 1 L .33 0", "M .10 0 L .56 0"],
    "2": ["M .03 .75 C .05 .93 .17 1 .31 1 C .48 1 .59 .89 .59 .73 C .59 .54 .42 .41 .02 0 L .62 0"],
    "3": ["M .05 .85 C .10 .95 .19 1 .31 1 C .47 1 .57 .90 .57 .76 C .57 .61 .45 .53 .25 .53 C .48 .53 .61 .43 .61 .27 C .61 .10 .48 0 .30 0 C .15 0 .05 .07 .01 .18"],
    "4": ["M .47 0 L .47 1 L 0 .29 L .62 .29"],
    "5": ["M .56 1 L .12 1 L .08 .55 C .15 .62 .22 .64 .31 .64 C .50 .64 .61 .51 .61 .33 C .61 .13 .48 0 .29 0 C .15 0 .05 .07 .01 .18"],
    "6": ["M .55 .89 C .48 .97 .41 1 .33 1 C .12 1 .01 .80 .01 .46 C .01 .16 .12 0 .31 0 C .49 0 .61 .13 .61 .31 C .61 .49 .49 .61 .32 .61 C .16 .61 .04 .51 .01 .37"],
    "7": ["M .02 1 L .61 1 L .22 0"],
    "8": ["M .31 .54 C .14 .54 .05 .64 .05 .77 C .05 .91 .16 1 .31 1 C .46 1 .57 .91 .57 .77 C .57 .64 .48 .54 .31 .54 C .12 .54 .01 .43 .01 .27 C .01 .10 .13 0 .31 0 C .49 0 .61 .10 .61 .27 C .61 .43 .50 .54 .31 .54"],
    "9": ["M .07 .11 C .14 .03 .21 0 .29 0 C .50 0 .61 .20 .61 .54 C .61 .84 .50 1 .31 1 C .13 1 .01 .87 .01 .69 C .01 .51 .13 .39 .30 .39 C .46 .39 .58 .49 .61 .63"]]
let DIGIT = 0.62, GAP = 0.24
/// Reads one stroke and returns it as a line of points.
func trace(_ text: String, _ place: (Double, Double) -> Point) -> Line {
    let words = text.split(separator: " ").map(String.init); var out: [Point] = [], i = 0, pen = (0.0, 0.0)
    func pair() -> (Double, Double) { let p = (Double(words[i])!, Double(words[i + 1])!); i += 2; return p }
    while i < words.count {
        let kind = words[i]; i += 1
        if kind == "C" {
            let a = pen, b = pair(), c = pair(), d = pair()
            for k in 1...20 { let t = Double(k) / 20, u = 1 - t; let w = (u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t)
                out.append(place(w.0 * a.0 + w.1 * b.0 + w.2 * c.0 + w.3 * d.0, w.0 * a.1 + w.1 * b.1 + w.2 * c.1 + w.3 * d.1)) }
            pen = d
        } else { pen = pair(); out.append(place(pen.0, pen.1)) }
    }
    return Line(out)
}
func labelWidth(_ text: String, _ height: Double) -> Double { height * (DIGIT * Double(text.count) + GAP * Double(max(0, text.count - 1))) }
/// All strokes of one digit, hanging from its top, turned by a small angle.
func strokes(of c: Character, left: Double, top: Double, height: Double, tilt: Double) -> [Line] {
    let hang = point(left + height * DIGIT / 2, top)
    return (STROKES[c] ?? []).map { trace($0) { x, y in
        let dx = (x - DIGIT / 2) * height, dy = (1 - y) * height
        return point(hang.x + dx * cos(tilt) - dy * sin(tilt), hang.y + dx * sin(tilt) + dy * cos(tilt)) } }
}
/// The part of several strokes that is already drawn, and where the thread ends right now.
func drawn(_ lines: [Line], _ share: Double) -> (pieces: [(Line, Double)], end: Point?) {
    var left = lines.reduce(0) { $0 + $1.length } * clamp(share), out: [(Line, Double)] = [], end: Point?
    for l in lines where left > 0 { let s = min(left, l.length); out.append((l, s)); end = l.at(s); left -= s }
    return (out, end)
}
/// A label while it is being drawn: the thread, its twist, and the points at which it is still growing.
struct Writing { var body: [[Point]] = [], braid: [[Point]] = [], ends: [Point] = [] }
/// Seconds a label needs to appear and to disappear: years take their time, the countdown is quick.
func pace(_ label: Label) -> (come: Double, go: Double) { label.line ? (0.62, 0.28) : (0.24, 0.12) }
func twist(_ l: Line, _ until: Double, _ k: Double, _ turn: Double) -> [Point] { l.piece(0, until, 2) { 1.7 * k * sin($0 / (5.2 * k) + turn) } }
/// Digit number i of a label at one age; it sways a little on its thread.
func add(_ i: Int, _ c: Character, of label: Label, _ age: Double, to w: inout Writing) {
    let come = pace(label).come, k = (label.height / 96).squareRoot(), left = label.x - labelWidth(label.text, label.height) / 2 + Double(i) * label.height * (DIGIT + GAP)
    let tilt = 0.035 * sin(age * 2.6 + Double(i) * 1.4) * (label.line ? 1 : 0.35), share = ease(ramp(age, come * 0.16 + 0.07 * Double(i), come + 0.07 * Double(i)))
    let state = drawn(strokes(of: c, left: left, top: label.y, height: label.height, tilt: tilt), share)
    for (l, s) in state.pieces { w.body.append(l.piece(0, s)); w.braid += [twist(l, s, k, 0), twist(l, s, k, .pi)] }
    if share < 1, let e = state.end { w.ends.append(e) }
}
func draw(_ label: Label, _ t: Double, _ ctx: CGContext) {
    guard t >= label.from, t < label.to else { return }
    let age = t - label.from, fade = ramp(label.to - t, 0, pace(label).go), shade = label.gold ? GOLD : SILVER; var w = Writing()
    if label.line { drawLine(label, age, fade, shade, ctx) }
    for (i, c) in label.text.enumerated() { add(i, c, of: label, age, to: &w) }
    ink(w, label.height / 96, fade, shade, ctx)
}
/// A dark rim, the thick thread, its bright twist, and a spark at every growing end.
func ink(_ w: Writing, _ k: Double, _ fade: Double, _ shade: Shade, _ ctx: CGContext) {
    let thick = 6.4 * pow(k, 0.72), root = k.squareRoot(), night = NSColor(red: 0.02, green: 0.05, blue: 0.20, alpha: 1)
    ctx.strokeAll(w.body, thick * 2.1, night, 0.62 * fade, glow: night, blur: 14 * root)
    ctx.strokeAll(w.body, thick, shade.soft, fade, glow: shade.glow, blur: 15 * root)
    ctx.strokeAll(w.braid, thick * 0.36, shade.core, fade, glow: shade.glow, blur: 5)
    for e in w.ends { star(ctx, e, 15 * root, fade, shade) }
}
/// The thread on which a year hangs, from edge to edge.
func drawLine(_ label: Label, _ age: Double, _ fade: Double, _ shade: Shade, _ ctx: CGContext) {
    let reach = ease(age / 0.3), sag = 10.0, y0 = label.y - 22, half = WD / 2 + 12
    func rope(_ side: Double) -> [Point] { (0...30).map { let u = 1 - reach * Double($0) / 30; return point(label.x + side * half * u, y0 + sag * (1 - u * u) + 6) } }
    let hooks = label.text.indices.enumerated().map { i, _ -> [Point] in
        let x = label.x - labelWidth(label.text, label.height) / 2 + Double(i) * label.height * (DIGIT + GAP) + label.height * DIGIT / 2, u = (x - label.x) / half
        return [point(x, y0 + sag * (1 - u * u) + 6), point(x, label.y)] }
    ctx.strokeAll([rope(-1), rope(1)], 5, NSColor(red: 0.02, green: 0.05, blue: 0.20, alpha: 1), 0.35 * fade, glow: NSColor(red: 0.01, green: 0.03, blue: 0.16, alpha: 1), blur: 8)
    ctx.strokeAll([rope(-1), rope(1)] + (reach >= 1 ? hooks : []), 2, shade.core, 0.95 * fade, glow: shade.glow, blur: 7)
}
/// A soft round shine.
func shine(_ ctx: CGContext, _ p: Point, _ radius: Double, _ alpha: Double, _ shade: Shade) {
    let colours = [shade.core.withAlphaComponent(alpha).cgColor, shade.soft.withAlphaComponent(alpha * 0.38).cgColor, shade.glow.withAlphaComponent(0).cgColor] as CFArray
    ctx.drawRadialGradient(CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB)!, colors: colours, locations: [0, 0.28, 1])!, startCenter: p, startRadius: 0, endCenter: p, endRadius: radius, options: [])
}
/// A star of light: a shine and fine rays that taper off to nothing.
func star(_ ctx: CGContext, _ p: Point, _ size: Double, _ alpha: Double, _ shade: Shade) {
    ctx.saveGState(); ctx.setBlendMode(.plusLighter); shine(ctx, p, size * 0.62, alpha, shade)
    ctx.setFillColor(shade.core.withAlphaComponent(alpha).cgColor); ctx.beginPath()
    let rays: [(turn: Double, long: Double, wide: Double)] = [(0, size, size * 0.045), (Double.pi / 2, size, size * 0.045), (Double.pi / 4, size * 0.4, size * 0.035), (Double.pi * 0.75, size * 0.4, size * 0.035)]
    for r in rays {
        let lx: Double = r.long * cos(r.turn), ly: Double = r.long * sin(r.turn), wx: Double = -r.wide * sin(r.turn), wy: Double = r.wide * cos(r.turn)
        ctx.addLines(between: [point(p.x + lx, p.y + ly), point(p.x + wx, p.y + wy), point(p.x - lx, p.y - ly), point(p.x - wx, p.y - wy)]); ctx.closePath()
    }
    ctx.fillPath(); ctx.restoreGState()
}

// ---------------------------------------------------------------- the web
let SPOKES = 14
let RINGS: [Double] = { var r = 34.0, out: [Double] = []; while r < 1500 { out.append(r); r = r * 1.19 + 16 }; return out }()
func spoke(_ i: Int, _ turn: Double) -> Double { 2 * .pi * (Double(i) + 0.42 * (chance(i % SPOKES, 3) - 0.5)) / Double(SPOKES) + turn }
/// One round of the web: the thread sags a little between two spokes.
func ring(_ hub: Point, _ r: Double, _ turn: Double) -> [Point] {
    var out: [Point] = []
    for i in 0..<SPOKES {
        let a = spoke(i, turn), b = i + 1 == SPOKES ? spoke(0, turn) + 2 * .pi : spoke(i + 1, turn), p = point(hub.x + r * cos(a), hub.y + r * sin(a)), q = point(hub.x + r * cos(b), hub.y + r * sin(b))
        let m = (a + b) / 2, c = point(hub.x + r * 0.80 * cos(m), hub.y + r * 0.80 * sin(m))
        for k in 0..<8 { let t = Double(k) / 8, u = 1 - t; out.append(point(u * u * p.x + 2 * u * t * c.x + t * t * q.x, u * u * p.y + 2 * u * t * c.y + t * t * q.y)) }
    }
    return out + [out[0]]
}
/// How far the web must reach until it covers the whole picture, seen from its middle.
func cover(_ hub: Point) -> Double { [point(0, 0), point(WD, 0), point(0, HD), point(WD, HD)].map { distance(hub, $0) }.max()! / 0.80 + 20 }
func tilt(_ e: Enter) -> Double { 0.6 * (e.x / WD - 0.5) }
func reach(_ e: Enter, _ age: Double) -> Double { let u = clamp(age / e.seconds); return cover(point(e.x, e.y)) * (0.25 * u + 0.75 * u * u) }
func webMask(_ mask: Mask, _ e: Enter, _ age: Double) {
    mask.fill(0); mask.ctx.setFillColor(gray: 1, alpha: 1); mask.ctx.beginPath(); mask.ctx.addLines(between: ring(point(e.x, e.y), reach(e, age), tilt(e))); mask.ctx.closePath(); mask.ctx.fillPath()
}
func drawWeb(_ e: Enter, _ age: Double, _ ctx: CGContext) {
    let hub = point(e.x, e.y), r = reach(e, age), shade = e.gold ? GOLD : SILVER, alpha = 1 - ramp(age, e.seconds * 0.85, e.seconds + 0.45), turn = tilt(e)
    guard alpha > 0 else { return }
    let ahead = r + 90 * clamp(age / 0.12), spokes = (0..<SPOKES).map { i -> [Point] in let a = spoke(i, turn); return [hub, point(hub.x + ahead * cos(a), hub.y + ahead * sin(a))] }
    let rings = RINGS.filter { $0 < r }.map { ring(hub, $0, turn) }
    ctx.strokeAll(spokes + rings, 1.7, shade.core, 0.92 * alpha, glow: shade.glow, blur: 9)
    if age < e.seconds { ctx.strokeAll([ring(hub, r, turn)], 3.4, shade.core, alpha, glow: shade.glow, blur: 18) }
}

// ---------------------------------------------------------------- the thread he throws
let THROW = 0.38
/// From his legs to the middle of the new web: first in a high curve, then pulled tight.
func thrown(_ a: Point, _ b: Point, _ share: Double) -> Line {
    let high = 0.34 * distance(a, b) * (1 - share), c = point((a.x + b.x) / 2, (a.y + b.y) / 2 - high)
    return Line((0...40).map { let t = Double($0) / 40, u = 1 - t; return point(u * u * a.x + 2 * u * t * c.x + t * t * b.x, u * u * a.y + 2 * u * t * c.y + t * t * b.y) })
}
func drawThrow(_ e: Enter, _ age: Double, _ ctx: CGContext) {
    guard let x = e.fromX, let y = e.fromY, age > -THROW, age < 0.35 else { return }
    let shade = e.gold ? GOLD : SILVER, fade = 1 - ramp(age, 0.12, 0.35), share = ease(ramp(age, -THROW, -0.02)), line = thrown(point(x, y), point(e.x, e.y), share), end = line.length * share
    ctx.stroke([line.piece(0, end)], 5, shade.soft, 0.35 * fade, glow: shade.glow, blur: 14); ctx.stroke([line.piece(0, end)], 2.4, shade.core, fade, glow: shade.glow, blur: 7)
    star(ctx, line.at(end), 30, fade * (1 - ramp(age, 0, 0.12)), shade); shine(ctx, point(x, y), 26, 0.8 * fade, shade)
}

// ---------------------------------------------------------------- the ribbon of light
let BRUSH = 372.0
/// The way of the light through the picture: upwards or downwards, starting on the left or on the right.
let WAYS: [Line] = (0..<4).map { way in
    let p: [(Double, Double)] = [(-0.16, 0.97), (0.20, 0.80), (0.62, 0.83), (0.90, 0.66), (0.62, 0.50), (0.22, 0.52), (0.09, 0.33), (0.34, 0.16), (0.70, 0.17), (1.20, 0.02)]
    return rounded(curve(p.map { x, y in point((way % 2 == 0 ? x : 1 - x) * WD, (way < 2 ? y : 1 - y) * HD) }), 78)
}
func paintMask(_ small: Mask, _ mask: Mask, _ way: Line, _ share: Double) {
    small.fill(0); small.ctx.setStrokeColor(gray: 1, alpha: 1); small.ctx.setLineWidth(BRUSH)
    let p = way.piece(0, way.length * clamp(share / 0.93), 14)
    if p.count > 1 { small.ctx.beginPath(); small.ctx.addLines(between: p); small.ctx.strokePath() }
    let rest = ramp(share, 0.80, 1); if rest > 0 { small.ctx.setFillColor(gray: 1, alpha: rest); small.ctx.fill(CGRect(x: 0, y: 0, width: WD, height: HD)) }
    small.soften(13); mask.ctx.put(small.ctx.makeImage()!, CGRect(x: 0, y: 0, width: WD, height: HD))
}
/// Light that spreads in a circle from one point.
func burstMask(_ small: Mask, _ mask: Mask, _ from: Point, _ share: Double) {
    let r = 1080 * pow(share, 1.25) - 30
    small.fill(0); if r > 0 { small.ctx.setFillColor(gray: 1, alpha: 1); small.ctx.fillEllipse(in: CGRect(x: from.x - r, y: from.y - r, width: 2 * r, height: 2 * r)) }
    small.soften(17); mask.ctx.put(small.ctx.makeImage()!, CGRect(x: 0, y: 0, width: WD, height: HD))
}
func lightMask(_ small: Mask, _ mask: Mask, _ p: Paint, _ t: Double) {
    if let q = p.source { burstMask(small, mask, q, progress(p, t)) } else { paintMask(small, mask, WAYS[p.way], progress(p, t)) }
}
/// Rays and sparks that fly out of the point where the light is born.
func drawBurst(_ p: Paint, _ from: Point, _ t: Double, _ ctx: CGContext) {
    let u = (t - p.at) / p.seconds, strong = ramp(u, -0.15, 0.1) * (1 - ramp(u, 0.35, 1))
    ctx.saveGState(); ctx.setBlendMode(.plusLighter)
    if strong > 0 { shine(ctx, from, 330 * strong, 0.95 * strong, GOLD); star(ctx, from, 150 * strong, 0.8 * strong, GOLD) }
    if u > 0 { for i in 0..<70 { drawSpark(i, from, u, ctx) } }
    ctx.restoreGState()
}
/// One spark on its way outwards; every one has its own direction, distance and life.
func drawSpark(_ i: Int, _ from: Point, _ u: Double, _ ctx: CGContext) {
    let a = 2 * .pi * chance(i, 11), far = (160 + 520 * chance(i, 12)) * pow(clamp(u / 1.5), 0.6), fade = sin(.pi * clamp(u / (0.9 + 0.6 * chance(i, 13))))
    if fade > 0.001 { star(ctx, point(from.x + far * cos(a), from.y + far * sin(a) + 40 * u * u), 5 + 12 * chance(i, 14), fade, GOLD) }
}
func drawLight(_ p: Paint, _ t: Double, _ ctx: CGContext) { if let q = p.source { drawBurst(p, q, t, ctx) } else { drawRibbon(p, t, ctx) } }
/// How far the light has come: a little slower at both ends.
func progress(_ p: Paint, _ t: Double) -> Double { let u = clamp((t - p.at) / p.seconds); return 0.45 * u + 0.55 * ease(u) }
func drawRibbon(_ p: Paint, _ t: Double, _ ctx: CGContext) {
    let u = (t - p.at) / p.seconds, way = WAYS[p.way], fade = 1 - ramp(u, 0.92, 1.12)
    guard u > 0, u < 1.9 else { return }
    let head = way.length * progress(p, t) / 0.93; ctx.saveGState(); ctx.setBlendMode(.plusLighter)
    if fade > 0 { drawBand(way, head, t, fade, ctx); star(ctx, way.at(head), 40, fade, SILVER); shine(ctx, way.at(head), 95, 0.85 * fade, SILVER) }
    ctx.restoreGState(); sparkle(p, u, way, SILVER, ctx)
}
/// The ribbon itself: a waving, see-through band of light between two bright edges, fading towards its tail.
func drawBand(_ way: Line, _ head: Double, _ t: Double, _ fade: Double, _ ctx: CGContext) {
    let tail = max(0, head - 900), pieces = 40; ctx.saveGState(); ctx.setLineCap(.butt); defer { ctx.restoreGState() }
    for k in 0..<pieces {
        let a = tail + (head - tail) * Double(k) / Double(pieces), b = tail + (head - tail) * Double(k + 1) / Double(pieces), strong = pow(Double(k + 1) / Double(pieces), 1.5) * fade
        func wave(_ n: Double) -> (Double) -> Double { { s in (4 + 30 * clamp((head - s) / 300)) * sin(s / (88 + 12 * n) + n * 1.9 - t * 7) } }
        let left = way.piece(a, b, 6, wave(0)), right = way.piece(a, b, 6, wave(1.15))
        ctx.stroke([way.piece(a, b, 6)], 34, SILVER.glow, 0.10 * strong, glow: SILVER.glow, blur: 30)
        ctx.setFillColor(SILVER.soft.withAlphaComponent(0.55 * strong).cgColor); ctx.beginPath(); ctx.addLines(between: left + right.reversed()); ctx.fillPath()
        ctx.strokeAll([left, right], 2.6, SILVER.core, strong, glow: SILVER.glow, blur: 16)
        ctx.strokeAll([way.piece(a, b, 6, wave(2.3)), way.piece(a, b, 6, wave(3.4))], 1.3, SILVER.core, 0.7 * strong, glow: SILVER.glow, blur: 7)
    }
}
/// Sparks that the light leaves behind on its way.
func sparkle(_ p: Paint, _ u: Double, _ way: Line, _ shade: Shade, _ ctx: CGContext) {
    for i in 0..<84 {
        let born = 0.93 * chance(i, 1), life = 0.35 + 0.5 * chance(i, 2), age = (u - born) / life
        if age <= 0 || age >= 1 { continue }
        let s = way.length * (0.45 * born + 0.55 * ease(born)) / 0.93, q = way.at(s), c = way.across(s), side = (chance(i, 4) - 0.5) * 250, twinkle = 0.55 + 0.45 * sin(age * 22 + Double(i))
        star(ctx, point(q.x + c.x * side * (0.35 + 0.65 * age), q.y + c.y * side * (0.35 + 0.65 * age) + 34 * age * age), 5 + 13 * chance(i, 5) * (1 - 0.5 * age), sin(.pi * age) * twinkle, shade)
    }
}

// ---------------------------------------------------------------- one scene
final class Player {
    let shot: Shot, real: Clip, picture = Picture(), woven: Picture?; var thread: Clip?, inset: Clip?
    init(_ s: Shot, _ first: Double) {
        shot = s; let skip = max(0, first - s.at)
        real = Clip(s.file, min(s.last, s.start + skip * Double(s.pace ?? 1)))
        thread = s.thread.flatMap { f in s.paint.map { skip < $0.at + $0.seconds - s.at } ?? false ? Clip(f, s.start + skip) : nil }
        woven = s.thread == nil ? nil : Picture()
        inset = s.inset.map { Clip($0.file, $0.start + skip, 960, 720) }
    }
    /// The picture of this scene at one moment of the film; must be asked for once per frame.
    func show(_ t: Double, _ small: Mask, _ mask: Mask, into out: Picture) {
        for _ in 0..<(shot.pace ?? 1) { real.next() }
        memcpy(picture.data, real.data, PIXELS * 4)
        if let i = inset, let plan = shot.inset { i.next(); zoom(plan, i, t, out) } else if let p = shot.paint, t < p.at + p.seconds { light(p, t, small, mask, out) } else { thread = nil; out.copy(from: picture) }
    }
    /// The scene woven from thread, and as much of the real one as the light has already painted.
    func light(_ p: Paint, _ t: Double, _ small: Mask, _ mask: Mask, _ out: Picture) {
        guard let th = thread, let w = woven else { out.copy(from: picture); return }
        th.next(); memcpy(w.data, th.data, PIXELS * 4)
        if t <= p.at { out.copy(from: w); return }
        lightMask(small, mask, p, t); mix(w, picture, mask.data, p.source == nil ? (140, 110, 80) : (30, 90, 120), into: out)
    }
    /// A video call: first only the small screen, then the camera moves back and shows the room around it.
    func zoom(_ plan: Inset, _ call: Clip, _ t: Double, _ out: Picture) {
        let u = ease(ramp(t, plan.from, plan.to)) * (1 - ease(ramp(t, plan.back, plan.end))), z = exp(log(plan.near) * (1 - u)), screen = CGRect(x: plan.x, y: plan.y, width: plan.w, height: plan.h)
        let focus = between(point(screen.midX, screen.midY), point(WD / 2, HD / 2), u), room = picture.ctx.makeImage()!, c = out.ctx
        c.saveGState(); c.translateBy(x: WD / 2, y: HD / 2); c.scaleBy(x: z, y: z); c.translateBy(x: -focus.x, y: -focus.y)
        c.put(room, CGRect(x: 0, y: 0, width: WD, height: HD))
        c.saveGState(); c.beginPath(); c.addLines(between: [point(plan.x + plan.lean, plan.y), point(plan.x + plan.w - plan.lean, plan.y), point(plan.x + plan.w, plan.y + plan.h), point(plan.x, plan.y + plan.h)]); c.closePath(); c.clip()
        let high = screen.width * 3 / 4; c.put(call.image(), CGRect(x: screen.minX, y: screen.midY - high / 2, width: screen.width, height: high)); c.restoreGState(); c.restoreGState()
    }
}

// ---------------------------------------------------------------- the film
/// Everything that is on screen at one moment.
final class Loom {
    var players: [Int: Player] = [:]; let a = Picture(), b = Picture(), out = Picture(), small = Mask(W / 4, H / 4), mask = Mask(W, H)
    func player(_ i: Int, _ t: Double) -> Player { if players[i] == nil { players[i] = Player(film.shots[i], t) }; return players[i]! }
    func render(_ frame: Int) -> Picture {
        let t = Double(frame) / film.fps + 1e-6, live = film.shots.indices.filter { film.shots[$0].at <= t && t < film.shots[$0].until }
        for i in Array(players.keys) where !live.contains(i) { players[i] = nil }
        precondition(!live.isEmpty, "no scene at \(t)"); scenes(live, t); decorate(t); fades(t); return out
    }
    /// One scene, or two while one gives way to the other.
    func scenes(_ live: [Int], _ t: Double) {
        if live.count == 1 { player(live[0], t).show(t, small, mask, into: out); return }
        player(live[0], t).show(t, small, mask, into: a); player(live[1], t).show(t, small, mask, into: b); arrive(film.shots[live[1]], t)
    }
    /// The old picture gives way to the new one.
    func arrive(_ s: Shot, _ t: Double) {
        guard let e = s.enter else { out.copy(from: b); return }
        let u = clamp((t - s.at) / e.seconds)
        if e.kind == "web" { webMask(mask, e, t - s.at); mix(a, b, mask.data, (0, 0, 0), into: out); return }
        if e.kind == "flash" { through(u); return }
        memset(mask.data, Int32(255 * u), PIXELS); mix(a, b, mask.data, (0, 0, 0), into: out)
    }
    /// Through the flash of a firework.
    func through(_ u: Double) {
        out.copy(from: u < 0.5 ? a : b); let c = out.ctx
        c.saveGState(); c.setFillColor(NSColor(red: 1, green: 0.95, blue: 0.86, alpha: 1 - abs(2 * u - 1)).cgColor); c.fill(CGRect(x: 0, y: 0, width: WD, height: HD)); c.restoreGState()
    }
    /// Webs, light, years and the threads he throws, in this order from back to front.
    func decorate(_ t: Double) {
        let c = out.ctx, enters = film.shots.compactMap { s in s.enter.map { ($0, t - s.at) } }
        enters.forEach { web($0, $1, c) }; film.shots.forEach { light($0, t, c) }
        film.labels.forEach { draw($0, t, c) }; enters.forEach { drawThrow($0, $1, c) }
    }
    func light(_ s: Shot, _ t: Double, _ c: CGContext) { if let p = s.paint, p.at - 0.2 < t, t < s.until { drawLight(p, t, c) } }
    func web(_ e: Enter, _ age: Double, _ c: CGContext) { if e.kind == "web", age >= 0, age < e.seconds + 0.45 { drawWeb(e, age, c) } }
    func fades(_ t: Double) {
        let dark = max(1 - ramp(t, 0, film.opening), film.closing > 0 ? ramp(t, film.seconds - film.closing, film.seconds) : 0)
        if dark > 0 { out.ctx.setFillColor(gray: 0, alpha: dark); out.ctx.fill(CGRect(x: 0, y: 0, width: WD, height: HD)) }
    }
}
func save(_ p: Picture, _ path: String) { try! NSBitmapImageRep(cgImage: p.ctx.makeImage()!).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: path)) }
func encoder(_ path: String) -> (Process, FileHandle) {
    let p = Process(), pipe = Pipe(); p.executableURL = URL(fileURLWithPath: film.ffmpeg); p.standardInput = pipe
    p.arguments = ["-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "\(W)x\(H)", "-r", "\(Int(film.fps))", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "11", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", path]
    try! p.run(); return (p, pipe.fileHandleForWriting)
}
