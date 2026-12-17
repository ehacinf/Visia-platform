import {expect,test} from '@playwright/test';
test('inicio de sesión y acceso a incidentes',async({page})=>{await page.goto('/login');await page.locator('input[type="password"]').press('Enter');await expect(page.getByRole('heading',{name:'Visión general'})).toBeVisible();await page.goto('/incidents');await expect(page.getByRole('heading',{name:'Incidentes'})).toBeVisible();const href=await page.getByRole('link',{name:/Abrir/}).first().getAttribute('href');expect(href).toBeTruthy();await page.goto(href!);await expect(page.getByText('Evento original')).toBeVisible()});

