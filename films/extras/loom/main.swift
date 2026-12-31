// loom cut.json out.mp4 [first frame] [last frame]        or        loom cut.json picture.png frame ...
import AppKit

let args = CommandLine.arguments
film = read(args[1])
if args[2].hasSuffix(".png") {
    for f in args.dropFirst(3).compactMap({ Int($0) }) { autoreleasepool { save(Loom().render(f), args.count > 4 ? args[2].replacingOccurrences(of: ".png", with: "-\(f).png") : args[2]) } }
} else {
    let total = Int((film.seconds * film.fps).rounded()), first = args.count > 3 ? Int(args[3])! : 0, last = args.count > 4 ? Int(args[4])! : total, (process, pipe) = encoder(args[2]), loom = Loom()
    for f in first..<min(last, total) { autoreleasepool { let p = loom.render(f); pipe.write(Data(bytesNoCopy: p.data, count: PIXELS * 4, deallocator: .none)) } }
    try! pipe.close(); process.waitUntilExit(); print(args[2], first, min(last, total))
}
