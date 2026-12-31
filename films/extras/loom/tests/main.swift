// Tests of the weaver's own functions: swiftc loom/loom.swift test_loom/main.swift -o test_weaver && ./test_weaver
import AppKit

film = try! JSONDecoder().decode(Film.self, from: Data(#"{"fps":24,"width":834,"height":1112,"seconds":1,"opening":0,"closing":0,"shots":[],"labels":[],"ffmpeg":""}"#.utf8))
var failed = 0, checks = 0
func check(_ ok: Bool, _ what: String) { checks += 1; if !ok { failed += 1; print("FAILED:", what) } }
func near(_ a: Double, _ b: Double, _ by: Double = 1e-6) -> Bool { abs(a - b) <= by }
func darkest(_ m: Mask) -> UInt8 { (0..<m.w * m.h).map { m.data[$0] }.min()! }
func brightest(_ m: Mask) -> UInt8 { (0..<m.w * m.h).map { m.data[$0] }.max()! }
func enter(_ x: Double, _ y: Double) -> Enter { Enter(kind: "web", seconds: 0.62, x: x, y: y, gold: false, fromX: nil, fromY: nil) }
func paint(_ way: Int, _ x: Double? = nil, _ y: Double? = nil) -> Paint { Paint(at: 2, seconds: 1, way: way, x: x, y: y) }
let years = Label(text: "2027", from: 0, to: 5, x: 360, y: 74, height: 100, gold: false, line: true), count = Label(text: "3", from: 0, to: 1, x: 360, y: 236, height: 280, gold: true, line: false)

// numbers
check(ramp(1, 2, 4) == 0 && ramp(3, 2, 4) == 0.5 && ramp(9, 2, 4) == 1 && ramp(2, 2, 2) == 1, "ramp")
check(ease(0) == 0 && ease(0.5) == 0.5 && ease(1) == 1 && ease(-3) == 0, "ease")
check((0..<200).allSatisfy { chance($0, 5) >= 0 && chance($0, 5) < 1 && chance($0, 5) == chance($0, 5) }, "chance stays between 0 and 1 and repeats itself")
// lines
let bend = Line([point(0, 0), point(30, 0), point(30, 40)])
check(bend.length == 70 && bend.at(50) == point(30, 20) && bend.at(-5) == point(0, 0) && bend.at(99) == point(30, 40), "points along a line")
check(bend.piece(10, 50).first! == point(10, 0) && near(bend.piece(10, 50).last!.y, 20) && bend.piece(5, 5).isEmpty, "a piece of a line")
let soft = rounded(Line([point(0, 0), point(300, 0), point(300, 300)]), 78)
check(near(soft.points.first!.x, 0) && near(soft.points.last!.y, 300) && !soft.points.contains { distance($0, point(300, 0)) < 15 }, "a rounded line keeps its ends and cuts the corner")
let pull = thrown(point(0, 100), point(100, 100), 1), high = thrown(point(0, 100), point(100, 100), 0)
check(near(pull.length, 100, 0.01) && high.at(high.length / 2).y < 90 && high.points.last! == point(100, 100), "a thrown thread flies high and is then pulled tight")
// digits
for (c, lines) in STROKES { let p = lines.flatMap { trace($0) { point($0, $1) }.points }; check(p.allSatisfy { $0.x >= -0.02 && $0.x <= 0.64 && $0.y >= -0.02 && $0.y <= 1.02 } && p.count > 1, "digit \(c) stays in its box") }
check("0123456789".allSatisfy { STROKES[$0] != nil } && near(labelWidth("2027", 100), 320), "all digits, and the width of a year")
let two = [Line([point(0, 0), point(10, 0)]), Line([point(0, 0), point(0, 30)])]
check(drawn(two, 0).pieces.isEmpty && drawn(two, 1).pieces.count == 2 && drawn(two, 0.5).pieces[1].1 == 10 && drawn(two, 0.5).end! == point(0, 10), "half drawn")
check(pace(years).come > pace(count).come, "years appear more slowly than the countdown")
var w = Writing(); for (i, c) in years.text.enumerated() { add(i, c, of: years, 0.4, to: &w) }; check(!w.body.isEmpty && !w.ends.isEmpty, "a label that is still being drawn")
w = Writing(); for (i, c) in years.text.enumerated() { add(i, c, of: years, 2, to: &w) }; check(w.body.count == 4 && w.ends.isEmpty, "a finished label")
// the web
for (x, y) in [(360.0, 480.0), (190, 748), (571, 166), (0, 0), (720, 960)] {
    let e = enter(x, y), m = Mask(W, H); webMask(m, e, e.seconds); check(darkest(m) == 255, "the web from \(x),\(y) covers everything at its end")
    webMask(m, e, 0.02); check(darkest(m) == 0, "and only little at its beginning")
}
check(ring(point(5, 5), 50, 0).first! == ring(point(5, 5), 50, 0).last!, "a round of the web is closed")
// the light
let small = Mask(W / 4, H / 4), mask = Mask(W, H)
for way in 0..<4 {
    check(WAYS[way].points.first!.x < 0 || WAYS[way].points.first!.x > WD, "way \(way) begins outside"); check(WAYS[way].points.last!.x < 0 || WAYS[way].points.last!.x > WD, "way \(way) ends outside")
    lightMask(small, mask, paint(way), 3); check(darkest(mask) >= 254, "way \(way) paints everything"); lightMask(small, mask, paint(way), 2); check(brightest(mask) == 0, "way \(way) begins with nothing")
}
lightMask(small, mask, paint(0, 329, 485), 3); check(darkest(mask) >= 254, "the burst reaches every corner")
lightMask(small, mask, paint(0, 360, 480), 2.3); check(mask.data[H / 2 * W + W / 2] == 255 && mask.data[0] == 0, "the burst begins in its middle")
check(paint(0).source == nil && paint(0, 3, 4).source == point(3, 4), "where the light comes from")
let steps = (0...50).map { progress(paint(0), 2 + Double($0) / 50) }; check(steps.first == 0 && near(steps.last!, 1) && zip(steps, steps.dropFirst()).allSatisfy { $0 < $1 }, "the light only moves forward")
// mixing
let a = Picture(), b = Picture(), o = Picture(); memset(a.data, 10, PIXELS * 4); memset(b.data, 200, PIXELS * 4)
memset(mask.data, 0, PIXELS); mix(a, b, mask.data, (9, 9, 9), into: o); check(o.data[0] == 10 && o.data[3] == 255, "black mask: the old picture")
memset(mask.data, 255, PIXELS); mix(a, b, mask.data, (9, 9, 9), into: o); check(o.data[0] == 200, "white mask: the new picture")
memset(mask.data, 128, PIXELS); mix(a, b, mask.data, (90, 0, 0), into: o); check(o.data[0] > o.data[1] + 60 && o.data[1] > 90, "grey mask: both, with a shine on the border")
print("checks:", checks, failed == 0 ? "all OK" : "\(failed) failed"); exit(failed == 0 ? 0 : 1)
