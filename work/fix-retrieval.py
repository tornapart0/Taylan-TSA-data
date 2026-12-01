from pathlib import Path
p=Path("work/assistant.mjs")
s=p.read_text()
def swap(old,new):
    global s
    if old not in s: raise ValueError(old)
    s=s.replace(old,new,1)
swap("if (!sourcePath && mode !== 'cad') {",r"""const requiresFile = mode === 'image' || (mode === 'schematic' &&
    /\b(?:redraw|page\s+\d+|from (?:a|the|my) (?:paper|pdf|file|figure|image)|this (?:paper|pdf|figure|image))\b/i.test(question));
  if (!sourcePath && requiresFile) {""")
swap("'POSIX path of (choose file with prompt \"Choose a local image or PDF\")'], { encoding: 'utf8' }).trim();",''' 'POSIX path of (choose file with prompt "Choose a local image or PDF")'], {
        encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'],
      }).trim();''')
swap('const source = sourcePath ?', 'let source = sourcePath ?')
swap("  const instruction = mode === 'schematic'",r"""  let designPrompt = question;
  if (mode === 'schematic' && !image) {
    const terms = words(normalizeTopic(question)).filter(term =>
      !['generate', 'draw', 'create', 'make', 'schematic', 'diagram', 'block'].includes(term));
    if (!terms.length) return console.log('Include a concept to diagram.');
    const topic = terms.join(' ');
    const ranked = searchZim(terms).map(p => ({ ...p, score:
      terms.filter(term => p.terms.has(term)).length + (normalizeTopic(p.title) === topic ? 5 : 0)
      + (normalizeTopic(p.quote).includes(topic) ? 3 : 0),
    })).filter(p => p.score > 0).sort((a, b) => b.score - a.score).slice(0, 6);
    if (!ranked.length) return console.log('I couldn’t find local source material for that schematic.');
    source = `Concept diagram · ${ranked[0].title}`;
    designPrompt = JSON.stringify({ question, passages: ranked.map(p => ({ title: p.title, text: p.quote })) });
  }
  const instruction = mode === 'schematic'""")
swap("? 'Redraw the supplied figure as a simplified labeled block diagram. Use at most 12 nodes with short labels, and list only visible connections. Use an empty label for unlabeled links. Return an empty unknowns list when nothing needs checking. Order nodes in reading order. Put unreadable or uncertain parts in unknowns. Return no nodes if there is no identifiable diagram.'", """? (image ? 'Redraw the supplied figure and show only visible connections.'
      : 'Create a conceptual schematic grounded in the supplied local excerpts. Show physical flow without inventing dimensions.')
      + ' Use up to 12 nodes with short labels. Leave unlabeled links blank. Flag unclear details in unknowns. Return no nodes if the material is insufficient.'""")
swap('    question, designSchemas[mode], image, 1400);','    designPrompt, designSchemas[mode], image, 1400);')
swap('function searchZim(terms) {','function searchZim(terms, scope) {')
swap(".filter(entry => entry.isFile() && /\\.zim$/i.test(entry.name))",".filter(entry => entry.isFile() && /\\.zim$/i.test(entry.name))\n    .filter(entry => !scope || entry.name.toLowerCase().startsWith(scope))")
start=s.index('  const lowerQuestion = question.toLowerCase()',s.index('async function research('))
end=s.index('  const title = ',start)
normal=s[start:end].replace('  const lowerQuestion = question.toLowerCase()', 'const normalizeTopic = value => value.toLowerCase()')
s=s[:start]+r"""  const lowerQuestion = normalizeTopic(question);
  const paperLookup = /\b(?:paper|papoer|study|journal article)\b/.test(lowerQuestion) &&
    /\b(?:name|title|find|recommend|relay|relsy|cite)\b/.test(lowerQuestion);
  const requestedArchive = /\b(?:mechanical engineering|engineering(?: stack exchange)?) zim\b/.test(lowerQuestion)
    ? 'engineering.stackexchange.com' : /\bwikipedia zim\b/.test(lowerQuestion)
      ? 'wikipedia_' : /\bappropedia zim\b/.test(lowerQuestion) ? 'appropedia_' : undefined;
  if (requestedArchive) passages = [];
  else if (paperLookup) passages = passages.filter(p => p.page && !programmingDocument.test(p.name));
"""+s[end:]
s=s.replace('function searchZim(terms, scope) {',normal+'\nfunction searchZim(terms, scope) {',1)
start=s.index('  const query = ',s.index('async function research('))
end=s.index('  const terms = ',start)
s=s[:start]+r"""  const query = (title ? lowerQuestion.replace(title.toLowerCase(), '') : lowerQuestion)
    .replace(/\b(?:the )?(?:wikipedia|(?:mechanical )?engineering(?: stack exchange)?|appropedia) zim(?: file)?\b/g, '');
  const queryWords = words(query).filter(term => !(engineering || paperLookup || requestedArchive) ||
    !['explain', 'review', 'design', 'trade', 'offs', 'reported', 'paper', 'papoer', 'relay', 'relsy', 'name', 'title',
      'find', 'writing', 'use', 'discusses', 'discuss', 'recommend'].includes(term));
"""+s[end:]
swap('  if (!title && !coding) passages = passages.concat(searchZim(terms));',"""  if (!title && !coding && (!paperLookup || requestedArchive)) passages = passages.concat(searchZim(terms, requestedArchive));
  if (paperLookup && !requestedArchive) {
    const topics = terms.filter(term => term.length > 2);
    const matching = passage => new Set(words(normalizeTopic(passage.name + ' ' + passage.quote)));
    passages = passages.filter(p => {
      const searchable = matching(p);
      return topics.filter(term => searchable.has(term)).length >= Math.min(topics.length, 2);
    }).map(p => ({ ...p, terms: matching(p) }));
  }""")
swap("  if (!candidates.length) return console.log('No matching passages in Books-and-Papers.');","  if (!candidates.length) return console.log(paperLookup ? 'No matching paper found in the selected local sources.' : 'No matching passages in the selected local sources.');")
swap("  const instruction = engineering\n", """  const instruction = paperLookup
    ? 'Identify a relevant paper from these passages. In "summary", give its title and explain what it studies. Include integer passage IDs in "ids". Only identify titles supported by the supplied evidence.'
    : engineering
""")
p.write_text(s)
