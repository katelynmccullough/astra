"""Recover only failed public-grounded research passes on explicit refresh."""
from copy import deepcopy
from coverage_research import merge

INITIAL = ('Critical facilities 1', 'Critical facilities 2')
SUPPLEMENT = ('Major crossings and missing services', 'Staging references')

def canonical(label):
    return str(label).removesuffix(' (alternate model)')

def failed_passes(previous):
    return {canonical(x.get('pass', '')) for x in (previous or {}).get('research_pass_failures', [])} & set(INITIAL + SUPPLEMENT)

def recover(points, catalog, previous, provider):
    """Preserve all prior findings; clear a failure only after a grounded recovery.
    Returns (evidence, has_new_grounded_results). No optimizer calls.
    """
    old = deepcopy(previous)
    wanted = failed_passes(old)
    out = old
    remaining = {canonical(x.get('pass', '')): dict(x) for x in old.get('research_pass_failures', [])}
    latest = {}
    history = list(old.get('recovery_history', []))
    successes = list(old.get('research_passes', []))
    new_requests = 0
    changed = False
    blocked = False
    for labels, gap in ((INITIAL, False), (SUPPLEMENT, True)):
        pending = [label for label in labels if label in wanted]
        if not pending or blocked:
            continue
        kwargs = dict(grounded=True, focused=True, gap_focus=gap, retry_passes=pending)
        if gap:
            kwargs['prior_names'] = [x['name'] for x in out.get('suggestions', [])]
        try:
            part = provider(points, catalog, **kwargs)
        except ValueError as exc:
            attempts = getattr(exc, 'research_attempts', [])
            new_requests += len(attempts)
            history.extend(attempts)
            out['usage_attempts'] = out.get('usage_attempts', []) + getattr(exc, 'research_usage', [])
            for d in attempts:
                label = canonical(d.get('research_pass', ''))
                if label in pending:
                    latest[label] = {**d, 'research_pass': label}
                    remaining[label] = {'pass': label, 'reason': d.get('reason') or str(exc)[:220]}
            if not attempts:
                for label in pending:
                    remaining[label] = {'pass': label, 'reason': str(exc)[:220]}
            blocked = any(s in str(exc).lower() for s in ('http ', 'quota', 'allowance', 'network', 'credentials', 'login', 'authentication'))
            continue
        new_requests += part.get('request_count', 0)
        diagnostics = part.get('diagnostics', [])
        history.extend(diagnostics)
        for d in diagnostics:
            label = canonical(d.get('research_pass', ''))
            if label not in pending:
                continue
            latest[label] = {**d, 'research_pass': label}
            # A completed call without any linked public records is not a recovery.
            if d.get('status') == 'completed' and d.get('source_linked', 0) > 0 and part.get('sources'):
                remaining.pop(label, None)
                if label not in successes:
                    successes.append(label)
            else:
                reason = d.get('reason') or 'No source-linked public records returned'
                remaining[label] = {'pass': label, 'reason': reason}
                latest[label].update(status='partial' if d.get('status') == 'completed' else d.get('status', 'failed'), reason=reason)
        if part.get('sources'):
            out = merge(out, part, limit=48)
            changed = True
        blocked = bool(part.get('provider_blocked'))
    # The normal research register shows the latest status for each batch.
    # Preserve prior attempts separately rather than displaying a stale failed row.
    previous_rows = old.get('diagnostics', [])
    rows = []
    added = set()
    for d in previous_rows:
        label = canonical(d.get('research_pass', ''))
        if label in latest:
            if label not in added:
                rows.append(latest[label]); added.add(label)
        else:
            rows.append(d)
    rows.extend(d for label, d in latest.items() if label not in added)
    failures = list(remaining.values())
    out.update(diagnostics=rows, recovery_history=history[-40:], research_passes=successes,
               research_pass_failures=failures, provider_blocked=blocked,
               request_count=old.get('request_count', 0)+new_requests,
               current_request_count=new_requests,
               mode='live_grounded' if changed else 'cached_grounded',
               warning=('Some Gemini research passes were incomplete: '+ '; '.join(x['pass']+' — '+x.get('reason','Unknown') for x in failures)) if failures else '')
    # Do not falsely clear a separate supplemental research failure.
    return out, changed
