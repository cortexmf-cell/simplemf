from django.shortcuts import render


def home(request):
    """Landing page view with coming soon message, resources, and news."""
    context = {
        'regulatory_bodies': [
            {'name': 'SEBI - Securities and Exchange Board of India', 'url': 'https://www.sebi.gov.in/'},
            {'name': 'AMFI - Association of Mutual Funds in India', 'url': 'https://www.amfiindia.com/'},
            {'name': 'RBI - Reserve Bank of India', 'url': 'https://www.rbi.org.in/'},
            {'name': 'NSE - National Stock Exchange', 'url': 'https://www.nseindia.com/'},
            {'name': 'BSE - Bombay Stock Exchange', 'url': 'https://www.bseindia.com/'},
        ],
        'news_items': [
            {'title': 'Mutual Fund Industry Reaches New Heights', 'date': 'October 2025'},
            {'title': 'Digital Investment Revolution in India', 'date': 'September 2025'},
            {'title': 'New SEBI Guidelines for Mutual Funds', 'date': 'August 2025'},
        ]
    }
    return render(request, 'main/home.html', context)


def onboarding(request):
    """Serve the old landing HTML under an onboarding URL.

    This uses the landing template copied to the project-level templates/landing/ folder.
    Named 'onboarding' so other parts of the app can redirect to 'main:onboarding'.
    """
    return render(request, 'landing/landing.html')
