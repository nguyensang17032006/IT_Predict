TARGET_DOMAINS = {'computer-science', 'information-technology', 'data-science'}

def get_domains(course):
    return {d.get('domainId') for d in course.get('domainTypes', []) or [] if isinstance(d, dict)}

def is_it_domain(course):
    return bool(get_domains(course) & TARGET_DOMAINS)
