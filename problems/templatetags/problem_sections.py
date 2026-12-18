import re

from django import template
register = template.Library()


SECTION_PATTERN = re.compile(
    r'(?im)^\s*(Kirish formati:|Chiqish formati:|Namuna\s+(\d+)\s*[—–-]\s*(kirish|chiqish):)\s*'
)


@register.filter
def problem_sections(description):
    """Split seeded statement text into safe, display-ready sections."""
    source = str(description or '')
    matches = list(SECTION_PATTERN.finditer(source))
    has_input = any(match.group(1).lower().startswith('kirish formati:') for match in matches)
    has_output = any(match.group(1).lower().startswith('chiqish formati:') for match in matches)
    sample_numbers = {match.group(2) for match in matches if match.group(2)}
    if not (has_input and has_output and sample_numbers):
        return {'structured': False, 'statement': source, 'samples': []}

    statement = source[:matches[0].start()].strip()
    sections = {'input_format': '', 'output_format': '', 'samples': {}}
    for index, match in enumerate(matches):
        content_start = match.end()
        content_end = matches[index + 1].start() if index + 1 < len(matches) else len(source)
        content = source[content_start:content_end].strip()
        label = match.group(1).lower()
        if label.startswith('kirish formati:'):
            sections['input_format'] = content
        elif label.startswith('chiqish formati:'):
            sections['output_format'] = content
        else:
            number = match.group(2)
            sample_type = match.group(3).lower()
            sample = sections['samples'].setdefault(number, {})
            sample[sample_type] = '' if content.casefold() == '(bo‘sh qator)' else content

    samples = [
        {
            'number': number,
            'input': sections['samples'][number].get('kirish', ''),
            'output': sections['samples'][number].get('chiqish', ''),
        }
        for number in sorted(sections['samples'], key=int)
    ]
    return {
        'structured': True,
        'statement': statement,
        'input_format': sections['input_format'],
        'output_format': sections['output_format'],
        'samples': samples,
    }
