<#
.SYNOPSIS
    Exporta as contas de usuário do Active Directory para CSV.

.DESCRIPTION
    Somente leitura. Não cria, não desativa e não apaga nada.
    Rode num computador com o módulo ActiveDirectory instalado
    (RSAT) ou direto num controlador de domínio, com uma conta
    que tenha permissão de leitura no AD.

.EXAMPLE
    .\Exportar-ContasAD.ps1
    .\Exportar-ContasAD.ps1 -Saida C:\temp\contas.csv
#>

param(
    [string]$Saida = ".\contas-ad.csv"
)

Import-Module ActiveDirectory -ErrorAction Stop

$usuarios = Get-ADUser -Filter * -Properties `
    DisplayName, EmailAddress, Department, Enabled, LastLogonDate, `
    WhenCreated, PasswordNeverExpires, PasswordLastSet, MemberOf

$dados = foreach ($u in $usuarios) {
    # MemberOf vem como DN completo; fica só o nome do grupo
    $grupos = $u.MemberOf | ForEach-Object {
        if ($_ -match '^CN=([^,]+)') { $Matches[1] }
    }

    [PSCustomObject]@{
        nome                = $u.DisplayName
        login               = $u.SamAccountName
        email               = $u.EmailAddress
        departamento        = $u.Department
        ativo               = $u.Enabled
        ultimo_logon        = if ($u.LastLogonDate) { $u.LastLogonDate.ToString("yyyy-MM-dd HH:mm:ss") } else { "" }
        criacao             = $u.WhenCreated.ToString("yyyy-MM-dd HH:mm:ss")
        senha_nunca_expira  = $u.PasswordNeverExpires
        ultima_troca_senha  = if ($u.PasswordLastSet) { $u.PasswordLastSet.ToString("yyyy-MM-dd HH:mm:ss") } else { "" }
        grupos              = ($grupos -join ";")
    }
}

$dados | Export-Csv -Path $Saida -NoTypeInformation -Encoding UTF8 -Delimiter ";"
Write-Host "Exportadas $($dados.Count) contas para $Saida"
