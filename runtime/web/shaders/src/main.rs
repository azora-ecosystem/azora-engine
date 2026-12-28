// Convert the engine's portable shader binaries with the same stage and
// slot remapping as the Vulkan driver. Keep Azora's clip coordinates.
use naga::{back::wgsl, front::spv, valid::*};
use std::{env, fs, path::Path};

fn convert(path: &Path) -> Result<(), Box<dyn std::error::Error>> {
    let bytes = fs::read(path)?;
    if bytes.len() < 140 || &bytes[..4] != b"AZV1" {
        return Err("invalid shader header".into());
    }
    let bindings = u32::from_le_bytes(bytes[8..12].try_into()?) as usize;
    let data = bytes.get(140 + 4 * bindings..).ok_or("truncated shader")?;
    let mut module = spv::parse_u8_slice(
        data,
        &spv::Options {
            adjust_coordinate_space: false,
            ..Default::default()
        },
    )?;
    // Non-mipmapped samplers clamp to level zero in the native driver.
    // Ask for that level explicitly, including inside divergent branches
    // where implicit screen-space derivatives would be undefined.
    for (_, function) in module.functions.iter_mut() {
        let expressions = &mut function.expressions;
        for id in expressions.iter().map(|(h, _)| h).collect::<Vec<_>>() {
            if let naga::Expression::ImageSample {
                sampler,
                level: naga::SampleLevel::Auto,
                ..
            } = expressions[id]
            {
                if let naga::Expression::GlobalVariable(handle) = expressions[sampler] {
                    let slot = module.global_variables[handle]
                        .binding
                        .ok_or("missing sampler")?
                        .binding as usize;
                    if slot < bindings && bytes[140 + slot * 4 + 2] & 4 == 0 {
                        if let naga::Expression::ImageSample { ref mut level, .. } = expressions[id]
                        {
                            *level = naga::SampleLevel::Zero;
                        }
                    }
                }
            }
        }
    }
    let info = Validator::new(ValidationFlags::all(), Capabilities::default()).validate(&module)?;
    let source = wgsl::write_string(&module, &info, wgsl::WriterFlags::empty())?;
    // WebGPU automatic layouts omit bindings unreachable from the entry.
    let mut used = vec![];
    for (id, variable) in module.global_variables.iter() {
        if let Some(binding) = variable.binding {
            if !info.get_entry_point(0)[id].is_empty() {
                used.push(u8::try_from(binding.binding)?);
            }
        }
    }
    fs::write(path.with_extension("bindings"), used)?;
    fs::write(path.with_extension("wgsl"), source)?;
    Ok(())
}
fn main() {
    let mut failed = false;
    for arg in env::args().skip(1) {
        if let Err(e) = convert(Path::new(&arg)) {
            eprintln!("{arg}: {e:?}");
            failed = true;
        }
    }
    if failed {
        std::process::exit(1);
    }
}
