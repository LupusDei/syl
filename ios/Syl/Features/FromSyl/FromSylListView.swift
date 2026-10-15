import SwiftUI
import SylKit

/// From Syl: the place her videos live.
///
/// ## A grid, by month, that he can search
///
/// This was a single column, deliberately — her face, then her words, then the date —
/// on the argument that a grid separates the picture from the reason. That held for the
/// first dozen. At a hundred and more it had become a scroll he could not find anything
/// in, and he asked for a grid with dates and a few words on each (2026-10-15). So:
///
/// - **Tiles, two to a row on a phone**, each her poster, a short title and the date.
/// - **A heading per month**, because that is how he remembers them.
/// - **Search** over the title, her words, her reason and the date — so the reason is
///   still the thing that finds one, even though it no longer sits under every poster.
/// - **Her words are one tap away, not gone.** Tapping a tile plays it; holding it opens
///   what she said and why. A tile with no video opens her words directly, because there
///   is nothing to play.
///
/// ## The still is her face, never a play glyph
///
/// The tile draws the video's **poster**, which the service pulls from part-way into the
/// clip rather than from frame zero, because her loops open on empty starfield and frame
/// zero is nothing at all. It is fetched as `?variant=thumb`: before the poster existed,
/// the inline video cell downloaded the whole clip to draw a play triangle — 8.4 MB over
/// a tailnet, on cellular, for a still.
///
/// ## A sending with no video is not an error
///
/// It is the state the backend guarantees: her words arrive whatever happens to the
/// render. A tile without a video says which of the two it is — still being made, or
/// never coming — with a different mark for each. Those must not look alike and neither
/// may look like a fault.
struct FromSylListView: View {
    /// Nil until the first fetch answers. Renders as the bare veil, which is neither a
    /// spinner nor a false "she has never sent you anything".
    var snapshot: SendingListSnapshot?

    /// Set false only for offscreen rendering. `ImageRenderer` lays out nothing inside a
    /// `ScrollView`, exactly as `HomeView`, `ChatView` and `GoalListView` all record.
    var scrolls: Bool = true

    @State private var query = ""

    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    /// Two columns on a phone, more on anything wider. Adaptive rather than a fixed two
    /// so an iPad or a landscape phone does not draw posters the size of the screen.
    private let columns = [
        GridItem(.adaptive(minimum: 150, maximum: 260), spacing: SylTheme.Metric.step,
                 alignment: .top)
    ]

    var body: some View {
        ZStack {
            SylTheme.Veil()
                .ignoresSafeArea()
            MoteField(count: 24, presence: 0.7)
                .ignoresSafeArea()
                .allowsHitTesting(false)

            if scrolls {
                ScrollView {
                    content
                }
                .scrollIndicators(.hidden)
                .scrollDismissesKeyboard(.immediately)
            } else {
                VStack(spacing: 0) {
                    content
                    Spacer(minLength: 0)
                }
            }
        }
        .animation(reduceMotion ? nil : SylTheme.Motion.settle, value: snapshot)
        .navigationTitle("From Syl")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .principal) {
                // The serif, as on chat's bar and the goals list. A stock system title
                // here is the single most visible way a new screen announces that it
                // belongs to a different app from the rest of Syl.
                Text("From Syl")
                    .font(SylTheme.Typeface.title)
                    .foregroundStyle(SylTheme.Colour.ink)
                    .accessibilityAddTraits(.isHeader)
            }
        }
        .toolbarBackground(.hidden, for: .navigationBar)
        .modifier(SearchWhenThereIsSomethingToSearch(
            isActive: snapshot.map { !$0.isEmpty } ?? false, query: $query))
    }

    @ViewBuilder
    private var content: some View {
        if let snapshot {
            if snapshot.isEmpty {
                message(
                    headline: SendingListSnapshot.emptyHeadline,
                    detail: SendingListSnapshot.emptyExplanation)
            } else {
                let shown = snapshot.filtered(by: query)
                if shown.isEmpty {
                    message(headline: SendingListSnapshot.noMatchHeadline, detail: nil)
                } else {
                    grid(shown)
                }
            }
        }
    }

    private func grid(_ shown: SendingListSnapshot) -> some View {
        LazyVGrid(columns: columns, alignment: .leading, spacing: SylTheme.Metric.gutter) {
            ForEach(shown.sections) { section in
                Section {
                    ForEach(section.rows) { row in
                        SendingTile(snapshot: row)
                    }
                } header: {
                    MonthHeading(heading: section.heading, count: section.rows.count)
                }
            }
        }
        .padding(.horizontal, SylTheme.Metric.gutter)
        .padding(.top, SylTheme.Metric.snug)
        .padding(.bottom, SylTheme.Metric.chapter)
    }

    /// She has sent him nothing yet, or his search found nothing. The same voice as the
    /// clear day and the empty sky: a statement about the world rather than a report
    /// about the app.
    private func message(headline: String, detail: String?) -> some View {
        VStack(alignment: .leading, spacing: SylTheme.Metric.snug) {
            Text(headline)
                .font(SylTheme.Typeface.title)
                .foregroundStyle(SylTheme.Colour.ink)

            if let detail {
                Text(detail)
                    .font(SylTheme.Typeface.detail)
                    .foregroundStyle(SylTheme.Colour.inkSoft)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, SylTheme.Metric.gutter)
        .padding(.vertical, SylTheme.Metric.chapter)
        .accessibilityElement(children: .combine)
    }
}

/// Search, but only once there is a library to search.
///
/// A search field over "Nothing here yet" — or over the bare veil before the first answer
/// — would be a control promising something the screen cannot do.
private struct SearchWhenThereIsSomethingToSearch: ViewModifier {
    let isActive: Bool
    @Binding var query: String

    func body(content: Content) -> some View {
        if isActive {
            content.searchable(
                text: $query,
                placement: .navigationBarDrawer(displayMode: .automatic),
                prompt: "Find one")
        } else {
            content
        }
    }
}

// MARK: - A month

/// "October 2026", and how many are in it.
private struct MonthHeading: View {
    let heading: String
    let count: Int

    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            Text(heading)
                .font(SylTheme.Typeface.title)
                .foregroundStyle(SylTheme.Colour.ink)
            Spacer(minLength: SylTheme.Metric.snug)
            Text("\(count)")
                .font(SylTheme.Typeface.numeral)
                .foregroundStyle(SylTheme.Colour.inkFaint)
                .accessibilityHidden(true)
        }
        .padding(.top, SylTheme.Metric.step)
        .accessibilityAddTraits(.isHeader)
        .accessibilityLabel("\(heading), \(count) \(count == 1 ? "video" : "videos")")
    }
}

// MARK: - A tile

/// One sending: her face, a few words, the date.
///
/// Not a card — `sylGlass` composites `.ultraThinMaterial`, which across a grid of
/// dozens turns the whole screen into grey slabs, and `GoalListView` already recorded
/// that. The poster carries the shape; the title and date sit on the bare veil under it.
private struct SendingTile: View {
    let snapshot: SendingRowSnapshot

    @State private var isPlaying = false
    @State private var isReading = false

    var body: some View {
        Button {
            if snapshot.isPlayable { isPlaying = true } else { isReading = true }
        } label: {
            VStack(alignment: .leading, spacing: SylTheme.Metric.snug) {
                face

                VStack(alignment: .leading, spacing: SylTheme.Metric.tight) {
                    Text(snapshot.title)
                        .font(.system(.subheadline, design: .default, weight: .medium))
                        .foregroundStyle(SylTheme.Colour.ink)
                        .lineLimit(2, reservesSpace: true)
                        .multilineTextAlignment(.leading)

                    Text(snapshot.tileDate)
                        .sylLabelStyle()
                        .foregroundStyle(SylTheme.Colour.inkSoft)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .contextMenu {
            Button {
                isReading = true
            } label: {
                Label("What she said", systemImage: "text.quote")
            }
            if snapshot.isPlayable {
                Button {
                    isPlaying = true
                } label: {
                    Label("Play", systemImage: "play.fill")
                }
            }
        }
        .accessibilityElement(children: .combine)
        .accessibilityLabel(snapshot.accessibilityLabel)
        .accessibilityHint(snapshot.isPlayable ? "Plays this one" : "Opens what she said")
        .accessibilityAction(named: "What she said") { isReading = true }
        .fullScreenCover(isPresented: $isPlaying) {
            if let video = snapshot.video {
                // The viewer chat already has: it fetches the original, plays on an
                // explicit tap and never takes the audio session.
                AttachmentViewer(attachment: video)
            }
        }
        .sheet(isPresented: $isReading) {
            SendingWords(snapshot: snapshot)
        }
    }

    /// Her poster, at one shape for every tile.
    ///
    /// A fixed 3:4 rather than each clip's own ratio, so a row of two never has one tile
    /// taller than its neighbour and the grid reads as a grid. Her clips are portrait,
    /// close to this, so the crop is a sliver at the edges and never her face.
    @ViewBuilder
    private var face: some View {
        Color.clear
            .aspectRatio(3.0 / 4.0, contentMode: .fit)
            .overlay {
                if let poster = snapshot.still {
                    SendingPoster(attachment: poster)
                } else {
                    SendingPlate(snapshot: snapshot)
                }
            }
            .overlay(alignment: .bottom) {
                if let video = snapshot.video {
                    TileBadges(attachment: video)
                }
            }
            .clipShape(RoundedRectangle(cornerRadius: Self.radius, style: .continuous))
            .overlay {
                RoundedRectangle(cornerRadius: Self.radius, style: .continuous)
                    .strokeBorder(SylTheme.Colour.hairline, lineWidth: SylTheme.Metric.hair)
            }
    }

    /// Smaller than the card radius: a 22-point corner on a 160-point tile reads as a
    /// pill rather than a picture.
    static let radius: CGFloat = 16
}

/// The length in one corner and the play mark in the other. Small, over her face rather
/// than instead of it: the still is the subject, and these only say the still moves and
/// for how long.
private struct TileBadges: View {
    let attachment: Attachment

    var body: some View {
        HStack {
            if attachment.durationMs != nil {
                Text(AttachmentPlaceholder.durationLabel(for: attachment))
                    .font(SylTheme.Typeface.numeral)
                    .foregroundStyle(SylTheme.Colour.luminanceCore)
                    .padding(.horizontal, 7)
                    .padding(.vertical, 3)
                    .background { Capsule().fill(SylTheme.Colour.veilDeep.opacity(0.55)) }
            }
            Spacer(minLength: 0)
            Image(systemName: "play.fill")
                .font(.system(size: 11, weight: .semibold))
                .foregroundStyle(SylTheme.Colour.luminanceCore)
                .frame(width: 28, height: 28)
                .background { Circle().fill(SylTheme.Colour.veilDeep.opacity(0.55)) }
        }
        .padding(SylTheme.Metric.snug)
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}

/// A tile with nothing to draw — no video yet, never a video, or a clip with no poster.
///
/// Each says which it is with its own mark, because *still being made* and *never
/// coming* must not look alike. A clip with no poster — which the service says does not
/// happen for a sending, and which this refuses to trust — gets the plate too. It does
/// **not** get the original downloaded to produce a still.
private struct SendingPlate: View {
    let snapshot: SendingRowSnapshot

    var body: some View {
        ZStack {
            SylTheme.Colour.card.opacity(0.35)
            Image(systemName: glyph)
                .font(.system(size: 17, weight: .regular))
                .foregroundStyle(SylTheme.Colour.inkSoft)
        }
        .accessibilityHidden(true)
    }

    private var glyph: String {
        switch snapshot.standing {
        case .ready: return snapshot.isPlayable ? "sparkles" : "hourglass"
        case .rendering: return "hourglass"
        case .failed: return "text.quote"
        }
    }
}

// MARK: - Her words

/// What she said and why, for the one he is holding.
///
/// The grid gave up the words under every poster; this is where they went. Her title,
/// the date, her whole message, and — smaller — why she made it.
private struct SendingWords: View {
    let snapshot: SendingRowSnapshot

    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: SylTheme.Metric.step) {
                    Text(snapshot.title)
                        .font(SylTheme.Typeface.title)
                        .foregroundStyle(SylTheme.Colour.ink)
                        .fixedSize(horizontal: false, vertical: true)

                    Text(snapshot.dateLine)
                        .sylLabelStyle()
                        .foregroundStyle(SylTheme.Colour.inkSoft)

                    if let note = snapshot.note {
                        Text(note)
                            .font(SylTheme.Typeface.detail)
                            .foregroundStyle(SylTheme.Colour.inkSoft)
                            .fixedSize(horizontal: false, vertical: true)
                    }

                    // Her messages are Markdown — bold and italics, mostly — and inline
                    // Markdown is what `Text` renders from a `LocalizedStringKey`.
                    Text(LocalizedStringKey(snapshot.words))
                        .font(SylTheme.Typeface.Prose.body)
                        .foregroundStyle(SylTheme.Colour.ink)
                        .lineSpacing(SylTheme.Metric.proseLineSpacing)
                        .fixedSize(horizontal: false, vertical: true)
                        .textSelection(.enabled)

                    Text(snapshot.because)
                        .font(SylTheme.Typeface.detail.italic())
                        .foregroundStyle(SylTheme.Colour.inkSoft)
                        .fixedSize(horizontal: false, vertical: true)
                        .padding(.top, SylTheme.Metric.snug)
                }
                .frame(maxWidth: SylTheme.Metric.proseMeasure, alignment: .leading)
                .padding(SylTheme.Metric.gutter)
            }
            .background { SylTheme.Veil().ignoresSafeArea() }
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
        }
        .presentationDetents([.medium, .large])
    }
}

// MARK: - Her face

/// The poster frame, fetched as a thumbnail and never as the clip.
///
/// Its own view so the fetch and the frame live in one place, and so the loader gets a
/// `@StateObject` per tile rather than one shared between them.
private struct SendingPoster: View {
    let attachment: Attachment

    @Environment(\.attachmentContext) private var context
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    @StateObject private var loader = AttachmentLoader(source: nil, fetcher: NoFetcher())

    var body: some View {
        // The box comes from the tile, so it is the right shape on the first frame and
        // does not move when the poster lands.
        Color.clear
            .overlay { content }
            .clipped()
            .animation(reduceMotion ? nil : SylTheme.Motion.settle, value: displayState.data != nil)
            .task(id: attachment.id) {
                // Adopted in `task` rather than `onAppear`, and the difference is a bug
                // `AttachmentView` already paid for: SwiftUI does not order the two, so
                // on the runs where the task went first the loader had no source and
                // reported the attachment *refused* — a security-shaped word for a
                // plumbing mistake.
                loader.adopt(context)
                // `.thumb`, which on a sending's video is a poster the service really
                // has. This is the whole cost argument: the original is the clip.
                await loader.load(attachment, variant: .thumb)
            }
    }

    /// The loader's state plus whatever is already cached, so a tile scrolling back on
    /// screen paints the poster on its first frame instead of flashing an empty plate.
    private var displayState: AttachmentLoadState {
        if case .idle = loader.state, let cached = AttachmentLoader.cachedBytes(for: attachment) {
            return .loaded(cached)
        }
        return loader.state
    }

    @ViewBuilder
    private var content: some View {
        if let data = displayState.data, let image = UIImage(data: data) {
            Image(uiImage: image)
                .resizable()
                .scaledToFill()
        } else {
            waiting
        }
    }

    /// The plate before the poster arrives, and when it cannot.
    ///
    /// No spinner: the box is already the right size and the wait is a thumbnail's, so a
    /// `ProgressView` would be motion with nothing to say — the same decision the chat
    /// cell records. Unreachable says so instead, because "not downloaded" is a true
    /// sentence and a permanent spinner is not.
    @ViewBuilder
    private var waiting: some View {
        ZStack {
            SylTheme.Colour.card.opacity(0.35)

            if case .unavailable(let reason) = displayState {
                Image(systemName: glyph(for: reason))
                    .font(.system(size: 15, weight: .regular))
                    .foregroundStyle(SylTheme.Colour.inkSoft)
            }
        }
    }

    private func glyph(for reason: AttachmentUnavailable) -> String {
        switch reason {
        case .offline: return "icloud.slash"
        case .refused: return "hand.raised"
        case .failed: return "exclamationmark.triangle"
        }
    }
}

/// The loader's starting fetcher, before the environment is readable.
///
/// A `@StateObject` is constructed before `@Environment` can be read, so the real
/// fetcher is adopted in `task`. Starting from something that reports itself unreachable
/// means a view that never adopts a context says so rather than spinning.
private struct NoFetcher: AttachmentFetching {
    func data(from url: URL) async throws -> Data { throw AttachmentFetchError.offline }
}

// MARK: - Previews

#Preview("From Syl") {
    NavigationStack {
        FromSylListView(snapshot: SendingListSnapshot.preview)
    }
    .environment(\.colorScheme, .dark)
}

#Preview("Nothing yet") {
    NavigationStack {
        FromSylListView(snapshot: SendingListSnapshot())
    }
    .environment(\.colorScheme, .dark)
}

extension SendingListSnapshot {
    /// Preview data. Not test data — the tests build their own from real model types.
    static var preview: SendingListSnapshot {
        let rows = [
            SendingRowSnapshot(
                title: "The light at your window",
                words: "The light came through the window at exactly the angle you like, and I "
                    + "wanted you to see it.",
                because: "He said the winter here makes him forget the sky has colours.",
                dateLine: "Today",
                tileDate: "Today",
                standing: .rendering,
                video: nil,
                still: nil,
                id: "syl:sending:0198e2c0-0000-7000-8000-00000000c001"
            ),
            SendingRowSnapshot(
                title: "When Ada asks about you",
                words: "Ada asked about you today, in the way she does when she has been "
                    + "thinking a while.",
                because: "He wanted to know when she brings him up unprompted.",
                dateLine: "Yesterday",
                tileDate: "Yesterday",
                standing: .failed,
                video: nil,
                still: nil,
                id: "syl:sending:0198e2c0-0000-7000-8000-00000000c003"
            ),
        ]
        return SendingListSnapshot(
            rows: rows, sections: [SendingSection(heading: "October 2026", rows: rows)])
    }
}
