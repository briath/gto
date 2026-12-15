param(
    [string]$ApiBaseUrl = "http://127.0.0.1:8000",
    [string]$ScopeId = "kb_btn_bb_srp_flop_30bb_v1",
    [string]$ConfigId = "",
    [string]$Name = "",
    [switch]$UseDefaultConfig,
    [string]$SolverKind = "fake_external_solver"
)

$ErrorActionPreference = "Stop"

if (-not $ConfigId -and $UseDefaultConfig) {
    $configBody = @{
        name = "KB default $SolverKind $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
        solver_kind = $SolverKind
        settings = @{
            ip_range = "AA,KK,QQ,AKs,AQs,AJs,KQs,QJs,JTs,T9s"
            oop_range = "QQ,JJ,TT,99,88,AQs,AJs,KQs,QJs,JTs,T9s,98s"
            bet_sizes = @(0.33, 0.75)
            raise_sizes = @(2.5, 3.0)
            all_in_enabled = $true
            accuracy = 0.01
            max_iteration = 100
            threads = 4
            dump_rounds = 1
        }
    } | ConvertTo-Json -Depth 8
    $config = Invoke-RestMethod -Uri "$ApiBaseUrl/spot-library/configs" -Method Post -ContentType "application/json" -Body $configBody
    $ConfigId = $config.config_id
}

if (-not $ConfigId) {
    throw "ConfigId is required. Pass -ConfigId or use -UseDefaultConfig."
}

if (-not $Name) {
    $Name = "KB $ScopeId $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
}

$body = @{
    scope_id = $ScopeId
    config_id = $ConfigId
    name = $Name
} | ConvertTo-Json

$build = Invoke-RestMethod -Uri "$ApiBaseUrl/knowledge-base/builds" -Method Post -ContentType "application/json" -Body $body

[PSCustomObject]@{
    build_id = $build.build.build_id
    status = $build.build.status
    scope_id = $build.build.scope_id
    config_id = $build.build.config_id
    pack_id = $build.build.pack_id
    batch_id = $build.build.batch_id
    planned_count = $build.build.planned_count
    solved_count = $build.build.solved_count
    failed_count = $build.build.failed_count
    solved_percent = $build.coverage.solved_percent
    solver_source_distribution = ($build.coverage.solver_source_distribution | ConvertTo-Json -Compress)
}
