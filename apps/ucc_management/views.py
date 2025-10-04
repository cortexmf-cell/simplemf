from django.shortcuts import render, redirect
from .forms import UCCForm
from .models import Member, UCC
from django.http import JsonResponse
import json

def create_ucc(request):
    if request.method == 'POST':
        form = UCCForm(request.POST)
        if form.is_valid():
            ucc = form.save(commit=False)
            # Get or create a default member
            member, created = Member.objects.get_or_create(member_id='DEFAULT_MEMBER')
            ucc.member = member
            ucc.save()
            return redirect('ucc_creation_success')
    else:
        form = UCCForm()
    return render(request, 'ucc_management/create_ucc.html', {'form': form})

def ucc_creation_success(request):
    return render(request, 'ucc_management/ucc_creation_success.html')

def validate_form_field(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        field_name = data.get('field_name')
        value = data.get('value')
        
        form = UCCForm({field_name: value})
        if form.is_valid() or not form.has_error(field_name):
            return JsonResponse({'is_valid': True})
        else:
            errors = form.errors.get(field_name)
            return JsonResponse({'is_valid': False, 'errors': errors})
    return JsonResponse({'status': 'bad request'}, status=400)
