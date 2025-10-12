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
