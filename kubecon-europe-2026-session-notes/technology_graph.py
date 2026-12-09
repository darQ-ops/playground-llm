import json
import math
import re
from collections import defaultdict
from html import escape, unescape
from pathlib import Path
from xml.etree import ElementTree as ET

from mkdocs.structure.files import File


technology_heading = re.compile(
    r"^### Related technologies[ \t]*\n+(.*?)(?=\n\s*---|\n#{1,6} |\Z)",
    re.MULTILINE | re.DOTALL,
)
related_sections = {}


def label(text):
    return escape(text, quote=False).replace("[", "\\[").replace("]", "\\]")


def graphml(talks, tags, memberships):
    root = ET.Element("graphml", xmlns="http://graphml.graphdrawing.org/xmlns")
    ET.SubElement(root, "key", id="label", **{"for": "node", "attr.name": "label", "attr.type": "string"})
    ET.SubElement(root, "key", id="kind", **{"for": "node", "attr.name": "kind", "attr.type": "string"})
    graph = ET.SubElement(root, "graph", id="sessions", edgedefault="undirected")
    for kind, nodes in (("session", talks), ("technology", tags)):
        for identifier, name in nodes.items():
            node = ET.SubElement(graph, "node", id=f"{kind}-{identifier}")
            ET.SubElement(node, "data", key="label").text = name
            ET.SubElement(node, "data", key="kind").text = kind
    for tag, sessions in memberships.items():
        for session in sorted(sessions):
            ET.SubElement(graph, "edge", source=f"session-{session}", target=f"technology-{tag}")
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def heat_map(titles, tag_labels, memberships):
    ranked = sorted(memberships, key=lambda tag: (-len(memberships[tag]), tag_labels[tag].casefold()))
    tags = ranked[:12]
    largest_pair = max(
        (len(memberships[a] & memberships[b]) for i, a in enumerate(tags) for b in tags[i + 1:]),
        default=1,
    ) or 1
    title_data = escape(json.dumps({key: unescape(value) for key, value in titles.items()}), quote=True)
    parts = [
        f'<section class="technology-map" data-titles="{title_data}">',
        '<div class="heat-map-scroll" tabindex="0" role="region" aria-label="Technology heat map">',
        '<table class="heat-map"><caption>12 most common technology tags</caption>',
        '<thead><tr><th scope="col">Technology</th>',
    ]
    for tag in tags:
        parts.append(f'<th scope="col">{escape(tag_labels[tag])}</th>')
    parts.append("</tr></thead><tbody>")
    for row in tags:
        row_name = tag_labels[row]
        parts.append(f'<tr><th scope="row">{escape(row_name)}</th>')
        for column in tags:
            shared = sorted(memberships[row] & memberships[column], key=lambda talk: titles[talk].casefold())
            if not shared:
                parts.append('<td class="heat-empty">0</td>')
                continue
            pair = row_name if row == column else f"{row_name} + {tag_labels[column]}"
            shade = "diagonal" if row == column else str(math.ceil(5 * math.sqrt(len(shared) / largest_pair)))
            label_text = escape(f"{pair}: {len(shared)} talks", quote=True)
            parts.append(
                f'<td><button type="button" class="heat-cell heat-{shade}" '
                f'aria-label="{label_text}" title="{label_text}" '
                f'aria-pressed="false" aria-controls="heat-map-talks" '
                f'data-talks="{escape(",".join(shared), quote=True)}">{len(shared)}</button></td>'
            )
        parts.append("</tr>")
    parts.extend([
        "</tbody></table></div>",
        '<div id="heat-map-talks" class="heat-results">',
        '<p class="heat-selection" role="status">Select a cell to see the matching talks.</p>',
        '<ul class="heat-talk-list"></ul></div></section>',
    ])
    return "\n".join(parts)


def on_files(files, config):
    related_sections.clear()
    titles, tags, tag_labels = {}, {}, {}
    memberships = defaultdict(set)
    for file in files.documentation_pages():
        if not file.src_uri.startswith("sessions/"):
            continue
        text = file.content_string
        session_id = Path(file.src_uri).stem
        titles[session_id] = text.splitlines()[0].removeprefix("# ").strip()
        match = technology_heading.search(text)
        if not match:
            continue
        session_tags = set()
        for raw in match[1].split(","):
            name = " ".join(raw.split()).strip(" -`")
            normalized = name.casefold()
            if normalized in {"", "none", "none identified", "unknown", "n/a"}:
                continue
            tag = tags.setdefault(normalized, str(len(tags) + 1))
            tag_labels.setdefault(tag, name)
            memberships[tag].add(session_id)
            session_tags.add(tag)
        related_sections[session_id] = session_tags

    directory = ["# All technologies", "", "[Back to the heat map](technologies.md)", ""]
    for tag, name in sorted(tag_labels.items(), key=lambda item: item[1].casefold()):
        sessions = sorted(memberships[tag], key=lambda session: titles[session].casefold())
        directory.append(f"- [{label(name)}](technologies/{tag}.md) ({len(sessions)})")
        page = [f"# {label(name)}", "", "[All technologies](../technologies.md)", "", "## Sessions", ""]
        page.extend(f"- [{label(titles[session])}](../sessions/{session}.md)" for session in sessions)
        files.append(File.generated(config, f"technologies/{tag}.md", content="\n".join(page) + "\n"))
    index = [
        "# Technology heat map", "",
        "Darker blue cells mean more talks share both tags. The outlined diagonal shows totals for a single tag. "
        "Select a cell to open its list of talks. Tags come from AI-generated summaries.", "",
        heat_map(titles, tag_labels, memberships), "",
        "[Browse all technology tags](technology-directory.md) · "
        "[Download the technology graph (GraphML)](assets/technology-graph.graphml)", "",
    ]
    files.append(File.generated(config, "technologies.md", content="\n".join(index)))
    files.append(File.generated(config, "technology-directory.md", content="\n".join(directory) + "\n"))
    files.append(File.generated(
        config, "assets/technology-graph.graphml", content=graphml(titles, tag_labels, memberships)
    ))

    for session, session_tags in list(related_sections.items()):
        candidates = defaultdict(set)
        for tag in session_tags:
            for other in memberships[tag] - {session}:
                candidates[other].add(tag)
        if not candidates:
            related_sections.pop(session)
            continue
        # A rare shared technology is more useful than a ubiquitous tag.
        scores = {
            other: sum(math.log((len(titles) + 1) / len(memberships[tag])) for tag in shared)
            for other, shared in candidates.items()
        }
        ranked = sorted(candidates, key=lambda other: (-scores[other], titles[other].casefold(), other))
        section = ["", "## Related sessions", ""]
        for other in ranked[:5]:
            shared = sorted(candidates[other], key=lambda tag: (len(memberships[tag]), tag_labels[tag].casefold()))
            links = ", ".join(f"[{label(tag_labels[tag])}](../technologies/{tag}.md)" for tag in shared)
            section.append(f"- [{label(titles[other])}]({other}.md) ({links})")
        related_sections[session] = "\n".join(section) + "\n"
    return files


def on_page_markdown(markdown, page, **kwargs):
    if page.file.src_uri.startswith("sessions/"):
        return markdown.rstrip() + "\n" + related_sections.get(Path(page.file.src_uri).stem, "")
    return markdown
