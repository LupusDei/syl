import Foundation
import SylKit

/// One sending, as a tile.
///
/// A small value per tile and nothing that spans the list. That is the shape `syl-008`
/// got wrong in a transcript and paid for with two watchdog terminations (plan R4), and
/// it matters more here than anywhere: a tile carries an `Attachment`, and a tile holding
/// the whole list's worth of them would hold the whole list's worth of posters.
struct SendingRowSnapshot: Identifiable, Equatable, Sendable {
    /// A few words that name it, for the tile. The service's title when it has written
    /// one; until then, the opening of her words cut to fit (see ``SendingTitle``).
    var title: String
    /// What she said. Already in his conversation and already the body of the push —
    /// this is the same sentence, kept, and one tap from the tile.
    var words: String
    /// Why she made it. Hers, not a caption, and the thing that makes *"show me the one
    /// about Ada"* answerable — which is why search reads it as well as the title.
    var because: String
    /// The date, written for a person: Today, Yesterday, or a day and a month.
    var dateLine: String
    /// The date at tile size: Today, Yesterday, or a day and a short month. The year is
    /// in the month heading above it, so the tile never repeats it.
    var tileDate: String
    /// Where the video got to.
    var standing: Standing
    /// The clip. Present exactly when there is one to play.
    var video: Attachment?
    /// What the tile draws as its still: **the video's poster**, `?variant=thumb`, which
    /// the service pulls from part-way into the clip rather than frame zero, because her
    /// loops open on empty starfield.
    ///
    /// **Separate from ``video`` on purpose.** It is set only when the attachment
    /// actually reports a thumbnail, so a tile can never fall back to the original to
    /// draw a still — that fallback is a whole clip, measured at 8.4 MB over a tailnet,
    /// spent on a frame. A clip with no poster is still playable; it simply does not get
    /// to spend that.
    var still: Attachment?

    var id: SylID

    /// Where the video got to, in the three shapes the screen has to draw.
    ///
    /// `rendering` and `failed` are **different states and must never look alike.**
    /// One means wait a minute; the other means there will never be a video for this
    /// one. Collapsing them would be the silence this project refuses, and neither may
    /// read as a bug — the words arrived, which is the half that was promised.
    enum Standing: Equatable, Sendable {
        case ready
        case rendering
        case failed
    }

    /// Whether there is anything to tap. False for both the states with no video, so a
    /// tile never offers a play control over nothing at all.
    var isPlayable: Bool { video != nil }

    /// The one line under the words when there is no video, in her voice.
    ///
    /// Nil for a ready sending: a tile that plays needs nothing explained.
    var note: String? {
        switch standing {
        case .ready: return nil
        case .rendering: return "I am still making the video for this one."
        case .failed: return "There is no video for this one. The words stand."
        }
    }

    /// What VoiceOver reads, in the order someone needs it: what it is, when, and then
    /// whether there is anything to play.
    var accessibilityLabel: String {
        var parts = [title, dateLine]
        if let note { parts.append(note) }
        if isPlayable { parts.append("Video") }
        return parts.joined(separator: ", ")
    }

    /// Whether every word of a search appears somewhere he could have meant.
    ///
    /// The title, her words, her reason and the date — because what he remembers about
    /// one is rarely its title. *"the dinosaur one"* is in the title; *"the one for
    /// Theo and the cookie"* is only in `because`; *"September"* is only in the date.
    /// Case and accents are ignored, and every word must match somewhere, so adding a
    /// word narrows rather than widens.
    func matches(_ query: String) -> Bool {
        let terms = query.split(whereSeparator: \.isWhitespace)
        guard !terms.isEmpty else { return true }
        let haystack = [title, words, because, dateLine].joined(separator: "\n")
        return terms.allSatisfy { term in
            haystack.range(of: term, options: [.caseInsensitive, .diacriticInsensitive]) != nil
        }
    }
}

/// The sendings of one month, under a heading.
///
/// A month is the unit he remembers them by — *"one of the September ones"* — and a
/// heading every few rows is what turns a long scroll into a place.
struct SendingSection: Identifiable, Equatable, Sendable {
    /// "October 2026", in his zone.
    var heading: String
    var rows: [SendingRowSnapshot]

    var id: String { heading }
}

/// The From Syl screen, prepared in one go.
struct SendingListSnapshot: Equatable, Sendable {
    /// Every tile, newest first.
    var rows: [SendingRowSnapshot] = []
    /// The same tiles, grouped by month, newest month first.
    var sections: [SendingSection] = []

    var isEmpty: Bool { rows.isEmpty }

    /// What the screen says when she has sent him nothing. A statement about the world,
    /// not a report about the app — and the view model never shows it until a fetch has
    /// actually answered, because "nothing yet" and "I have not asked" are different
    /// things.
    static let emptyHeadline = "Nothing here yet."
    static let emptyExplanation =
        "When there is something I want you to see, this is where it will be."

    /// What the screen says when a search finds nothing. Different from the empty
    /// library on purpose: one is about her, the other is about his query.
    static let noMatchHeadline = "Nothing by that name."

    /// The tiles a search leaves, still grouped by month, with empty months dropped.
    ///
    /// An empty query is the whole snapshot back, unchanged — so the screen can always
    /// draw `filtered(by:)` and never has to branch on whether he is searching.
    func filtered(by query: String) -> SendingListSnapshot {
        guard !query.trimmingCharacters(in: .whitespaces).isEmpty else { return self }
        let sections = sections.compactMap { section -> SendingSection? in
            let kept = section.rows.filter { $0.matches(query) }
            return kept.isEmpty ? nil : SendingSection(heading: section.heading, rows: kept)
        }
        return SendingListSnapshot(rows: sections.flatMap(\.rows), sections: sections)
    }

    /// Project rows off the disk into tiles on a screen.
    ///
    /// **Newest first, sorted here rather than assumed.** The service orders by
    /// `created_at DESC, id DESC` and the store orders again; this is the third place,
    /// and it is not redundant — the mock served this list in authoring order for a
    /// while and was schema-conformant the whole time, because ordering is not something
    /// a schema can express. A projection that inherited its order would have encoded
    /// that bug and looked green.
    static func project(
        _ sendings: [Sending],
        now: Date,
        calendar: Calendar = .current,
        timeZone: TimeZone = .current,
        locale: Locale = .current
    ) -> SendingListSnapshot {
        var days = calendar
        days.timeZone = timeZone
        days.locale = locale

        let ordered = sendings.sorted { left, right in
            left.createdAt == right.createdAt
                ? left.id.lowercased() > right.id.lowercased()
                : left.createdAt > right.createdAt
        }

        let rows = ordered.map { sending in
            let playable = sending.state == .ready ? sending.video : nil
            return SendingRowSnapshot(
                title: SendingTitle.of(sending),
                words: sending.words,
                because: sending.because,
                dateLine: dateLine(for: sending.createdAt, now: now, in: days, locale: locale),
                tileDate: tileDate(for: sending.createdAt, now: now, in: days, locale: locale),
                standing: standing(of: sending),
                // **Only a ready sending has a clip**, and a `video` present on any
                // other state would be the service contradicting itself. Reading the
                // state rather than the nullability means a tile can never offer to
                // play something that is not there.
                video: playable,
                // And only a clip that says it has a poster gets a still. Asking for
                // `?variant=thumb` where there is none is a 404; falling back to the
                // original is the whole clip.
                still: playable?.hasThumbnail == true ? playable : nil,
                id: sending.id
            )
        }

        // Grouped after sorting, so a month's tiles are already newest first and the
        // months come out in the same order. Keyed on the month in HIS zone: a
        // goodnight video sent at nine on the last evening of September is September's,
        // even though UTC has already turned the page.
        let monthStyle = Date.FormatStyle(locale: locale, calendar: days, timeZone: timeZone)
            .month(.wide).year()
        var sections: [SendingSection] = []
        for (row, sending) in zip(rows, ordered) {
            let heading = sending.createdAt.formatted(monthStyle)
            if sections.last?.heading == heading {
                sections[sections.count - 1].rows.append(row)
            } else {
                sections.append(SendingSection(heading: heading, rows: [row]))
            }
        }

        return SendingListSnapshot(rows: rows, sections: sections)
    }

    private static func standing(of sending: Sending) -> SendingRowSnapshot.Standing {
        switch sending.state {
        case .ready: return sending.video == nil ? .rendering : .ready
        case .pending: return .rendering
        case .failed: return .failed
        }
    }

    /// Today and Yesterday by name, because those are the two a person reads as a time
    /// rather than as a date. Nil otherwise.
    ///
    /// Against the injected `now`, never `isDateInToday`, which reads the system clock:
    /// a projection that consulted the wall clock would answer differently in a test at
    /// midnight than at noon, and this screen's whole job is dates.
    private static func relativeDay(for instant: Date, now: Date, in calendar: Calendar) -> String? {
        if calendar.isDate(instant, inSameDayAs: now) { return "Today" }
        if let yesterday = calendar.date(byAdding: .day, value: -1, to: now),
           calendar.isDate(instant, inSameDayAs: yesterday) {
            return "Yesterday"
        }
        return nil
    }

    /// The date, in **his** zone.
    ///
    /// Stored instants are UTC and half past nine on a Chicago evening is the following
    /// day in UTC — so a row formatted in the machine's zone would tell him a keepsake
    /// arrived on a day it did not.
    ///
    /// The year appears only when it is not this one; carrying it on every row would be
    /// noise on all of them.
    private static func dateLine(
        for instant: Date,
        now: Date,
        in calendar: Calendar,
        locale: Locale
    ) -> String {
        if let relative = relativeDay(for: instant, now: now, in: calendar) { return relative }

        let sameYear = calendar.component(.year, from: instant)
            == calendar.component(.year, from: now)
        let style = sameYear
            ? Date.FormatStyle(locale: locale, calendar: calendar, timeZone: calendar.timeZone)
                .day().month(.wide)
            : Date.FormatStyle(locale: locale, calendar: calendar, timeZone: calendar.timeZone)
                .day().month(.wide).year()
        return instant.formatted(style)
    }

    /// The date at tile size — "14 Oct" — in his zone. The month heading carries the
    /// year, so the tile never does.
    private static func tileDate(
        for instant: Date,
        now: Date,
        in calendar: Calendar,
        locale: Locale
    ) -> String {
        if let relative = relativeDay(for: instant, now: now, in: calendar) { return relative }
        return instant.formatted(
            Date.FormatStyle(locale: locale, calendar: calendar, timeZone: calendar.timeZone)
                .day().month(.abbreviated))
    }
}

/// The few words a tile is named by.
///
/// The service writes a title after the fact. Until it has — and for as long as the phone
/// is talking to a service that predates titles — the tile is named by the opening of her
/// own words, cut at a word boundary to fit two short lines. Never by `because`, which is
/// about him rather than about the video, and never by the render's file name.
enum SendingTitle {
    /// Longest title a tile draws before it is cut. Two lines of the tile's type at the
    /// narrowest phone width.
    static let limit = 48

    static func of(_ sending: Sending) -> String {
        if let title = sending.title?.trimmingCharacters(in: .whitespacesAndNewlines),
           !title.isEmpty {
            return title
        }
        return fallback(from: sending.words)
    }

    /// The first sentence of her words, plain, and short enough to be a name.
    static func fallback(from words: String) -> String {
        // Her messages are Markdown. A tile is not, and `**The last fifteen seconds**`
        // with its asterisks would read as a fault.
        let plain = words
            .replacingOccurrences(of: "**", with: "")
            .replacingOccurrences(of: "__", with: "")
            .replacingOccurrences(of: "`", with: "")
            .replacingOccurrences(of: "#", with: "")
        let firstLine = plain
            .split(whereSeparator: \.isNewline)
            .map { $0.trimmingCharacters(in: .whitespaces) }
            .first { !$0.isEmpty } ?? ""

        // The first sentence, when it ends soon enough to be worth stopping at.
        var candidate = firstLine
        if let end = firstLine.firstIndex(where: { ".!?—".contains($0) }),
           firstLine.distance(from: firstLine.startIndex, to: end) >= 8 {
            candidate = String(firstLine[..<end]).trimmingCharacters(in: .whitespaces)
        }

        guard candidate.count > limit else { return candidate }
        let cut = candidate.prefix(limit)
        let atWord = cut.lastIndex(of: " ").map { cut[..<$0] } ?? cut
        return atWord.trimmingCharacters(in: CharacterSet(charactersIn: " ,;:–-")) + "…"
    }
}
